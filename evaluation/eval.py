import os
import json
import logging
from decimal import Decimal

import sqlglot
from sqlglot.optimizer import optimize
from sqlglot import expressions as exp

from inconfidente_agent.agents import __all__ as agents
from inconfidente_agent.tools.postgres import execute_sql

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

os.environ["LANGSMITH_TRACING"] = "true"
os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
os.environ["LANGSMITH_API_KEY"] = (
    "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"
)
os.environ["LANGSMITH_PROJECT"] = "pr-somber-buffalo-6"

# Configuration: models and agent strategies to evaluate
LLM_MODELS = [
    "qwen3:14b",
    "llama3.1:8b",
    "mistral:7b",
]

AGENT_STRATEGIES = agents  # All agent classes from the module

# Store results per model and agent strategy
benchmark_results = {}




def are_queries_equivalent(q1, q2):
    """
    Verifica se duas queries SQL são semanticamente equivalentes,
    ignorando:
    - aliases diferentes
    - schemas (ex: public.)
    - ordem das colunas
    - uso de aliases em ORDER BY
    - diferenças triviais de formatação
    """
    try:
        ast1 = optimize(sqlglot.parse_one(q1))
        ast2 = optimize(sqlglot.parse_one(q2))
    except Exception as e:
        print("Erro ao fazer parse:", e)
        return False

    def canonical(ast):
        if not ast:
            return None

        # Remove aliases de projeções
        for alias in ast.find_all(exp.Alias):
            alias.replace(alias.this)

        # Remove schema (ex: public.expense_details -> expense_details)
        for table in ast.find_all(exp.Table):
            if table.args.get("db"):
                table.set("db", None)

        # Substitui aliases no ORDER BY pela expressão correspondente
        select_exprs = {c.alias_or_name: c.this.sql() for c in ast.expressions if isinstance(c, exp.Alias)}
        for order in ast.find_all(exp.Ordered):
            key = order.this.sql()
            if key in select_exprs:
                order.set("this", sqlglot.parse_one(select_exprs[key]))

        # Ordena colunas, tabelas e funções
        cols = sorted(str(c.sql()) for c in ast.find_all(exp.Column))
        tables = sorted(str(t.sql()) for t in ast.find_all(exp.Table))
        aggs = sorted(str(a.sql()) for a in ast.find_all(exp.Func))
        groups = sorted(str(g.sql()) for g in ast.find_all(exp.Group))
        orders = sorted(str(o.sql()) for o in ast.find_all(exp.Ordered))

        return (tuple(cols), tuple(tables), tuple(aggs), tuple(groups), tuple(orders), str(ast.expression).lower().strip())

    return canonical(ast1) == canonical(ast2)

def check_sql_equivalence(generated_sql, gold_sql):
    if generated_sql.strip().lower() == gold_sql.strip().lower():
        return True
    else:
        logger.error(f"""
            Discrepancy found between generated SQL and gold SQL.
            Generated SQL: {generated_sql}
            Gold SQL: {gold_sql}
        """)
        return False

def check_result_equivalence(result_generated, expected_result):
    """Check if two query results are equivalent."""
    if not isinstance(result_generated, list):
        logger.error(f"Generated result is not a list: {result_generated}")
        return False
    if sorted(result_generated) == sorted(expected_result):
        return True
    else:
        logger.error(f"""
            Discrepancy found between generated result and expected result.
            Generated Result: {result_generated}
            Expected Result: {expected_result}
        """)
        return False


def get_result_key(model: str, agent_name: str) -> str:
    """Generate a unique key for model-agent combination."""
    return f"{model}|{agent_name}"


def evaluate_case(case, model: str, agent_class):
    """
    Evaluate a single test case with a specific model and agent strategy.
    
    Args:
        case: Test case with 'input', 'gold_sql', 'id'
        model: LLM model name
        agent_class: Agent class to instantiate
        
    Returns:
        dict with evaluation results
    """
    question = case['input']
    expected_sql = case['gold_sql']
    test_id = case['id']
    agent_name = agent_class.__name__
    
    logger.info(
        f"Evaluating {test_id} with model={model}, agent={agent_name}"
    )
    
    try:
        # Instantiate agent with specific model
        agent = agent_class(model=model)
        
        state = {
            "messages": [{"role": "user", "content": question}],
            "structured_response": True
        }
        response = agent.run_core(state)
        
        generated_sql = response.sql_query
        result = execute_sql.invoke(generated_sql)
        expected_result = execute_sql.invoke(expected_sql)
        
        sql_correct = are_queries_equivalent(generated_sql, expected_sql)
        result_correct = check_result_equivalence(result, expected_result)
        
        return {
            'test_id': test_id,
            'model': model,
            'agent': agent_name,
            'sql_correct': sql_correct,
            'result_correct': result_correct,
            'generated_sql': generated_sql,
            'expected_sql': expected_sql,
            'result': str(result),
            'expected_result': str(expected_result),
            'error': None
        }
        
    except Exception as e:
        logger.error(
            f"Error evaluating {test_id} with {model}-{agent_name}: {e}"
        )
        return {
            'test_id': test_id,
            'model': model,
            'agent': agent_name,
            'sql_correct': False,
            'result_correct': False,
            'generated_sql': None,
            'expected_sql': expected_sql,
            'result': None,
            'expected_result': None,
            'error': str(e)
        }


def calculate_metrics(results_list):
    """
    Calculate evaluation metrics from a list of results.
    
    Returns:
        dict with execution_accuracy, exact_match, and metrics by level
    """
    if not results_list:
        return {
            'execution_accuracy_score': 0.0,
            'exact_match_score': 0.0,
            'total_cases': 0,
            'metrics_by_level': {}
        }
    
    total_cases = len(results_list)
    execution_accuracy_score = sum(
        1 for r in results_list if r['result_correct']
    ) / total_cases
    exact_match_score = sum(
        1 for r in results_list if r['sql_correct']
    ) / total_cases
    
    # Calculate metrics by difficulty level
    level_metrics = {
        'E': {'execution_accuracy': 0, 'exact_match': 0, 'total': 0},
        'M': {'execution_accuracy': 0, 'exact_match': 0, 'total': 0},
        'A': {'execution_accuracy': 0, 'exact_match': 0, 'total': 0}
    }
    
    for result in results_list:
        test_id = result['test_id']
        level = test_id[0] if test_id and test_id[0] in ['E', 'M', 'A'] else None
        
        if level in level_metrics:
            level_metrics[level]['total'] += 1
            if result['sql_correct']:
                level_metrics[level]['exact_match'] += 1
            if result['result_correct']:
                level_metrics[level]['execution_accuracy'] += 1
    
    # Calculate percentages
    metrics_by_level = {}
    for level, metrics in level_metrics.items():
        level_name = {'E': 'Easy', 'M': 'Medium', 'A': 'Advanced'}[level]
        if metrics['total'] > 0:
            metrics_by_level[level_name] = {
                'execution_accuracy_score': (
                    metrics['execution_accuracy'] / metrics['total']
                ),
                'exact_match_score': (
                    metrics['exact_match'] / metrics['total']
                ),
                'total_cases': metrics['total']
            }
        else:
            metrics_by_level[level_name] = {
                'execution_accuracy_score': 0.0,
                'exact_match_score': 0.0,
                'total_cases': 0
            }
    
    return {
        'execution_accuracy_score': execution_accuracy_score,
        'exact_match_score': exact_match_score,
        'total_cases': total_cases,
        'metrics_by_level': metrics_by_level
    }


def run_benchmark(
    models: list,
    agent_strategies: list,
    test_cases: list,
    max_cases: int = None
):
    """
    Run benchmark for all combinations of models and agent strategies.
    
    Args:
        models: List of LLM model names
        agent_strategies: List of agent classes
        test_cases: List of test cases
        max_cases: Maximum number of test cases to run (None for all)
        
    Returns:
        dict with all results organized by model and agent
    """
    all_results = []
    results_by_model = {}
    results_by_agent = {}
    results_by_combination = {}
    
    # Limit test cases if specified
    cases_to_run = test_cases[:max_cases] if max_cases else test_cases
    
    total_combinations = len(models) * len(agent_strategies) * len(cases_to_run)
    logger.info(
        f"Starting benchmark: {len(models)} models x "
        f"{len(agent_strategies)} agents x {len(cases_to_run)} cases = "
        f"{total_combinations} total evaluations"
    )
    
    current = 0
    for model in models:
        for agent_class in agent_strategies:
            agent_name = agent_class.__name__
            combination_key = get_result_key(model, agent_name)
            
            for case in cases_to_run:
                current += 1
                logger.info(
                    f"[{current}/{total_combinations}] Evaluating "
                    f"{case['id']} with {model} + {agent_name}"
                )
                
                result = evaluate_case(case, model, agent_class)
                all_results.append(result)
                
                # Organize by model
                if model not in results_by_model:
                    results_by_model[model] = []
                results_by_model[model].append(result)
                
                # Organize by agent
                if agent_name not in results_by_agent:
                    results_by_agent[agent_name] = []
                results_by_agent[agent_name].append(result)
                
                # Organize by combination
                if combination_key not in results_by_combination:
                    results_by_combination[combination_key] = []
                results_by_combination[combination_key].append(result)
    
    return {
        'all_results': all_results,
        'by_model': results_by_model,
        'by_agent': results_by_agent,
        'by_combination': results_by_combination
    }


def generate_report(benchmark_data):
    """
    Generate comprehensive report with metrics for each model and agent.
    
    Args:
        benchmark_data: dict from run_benchmark
        
    Returns:
        dict with complete report structure
    """
    report = {
        'overall_metrics': calculate_metrics(benchmark_data['all_results']),
        'metrics_by_model': {},
        'metrics_by_agent': {},
        'metrics_by_combination': {},
        'detailed_results': benchmark_data['all_results']
    }
    
    # Calculate metrics by model
    for model, results in benchmark_data['by_model'].items():
        report['metrics_by_model'][model] = calculate_metrics(results)
    
    # Calculate metrics by agent
    for agent, results in benchmark_data['by_agent'].items():
        report['metrics_by_agent'][agent] = calculate_metrics(results)
    
    # Calculate metrics by combination
    for combo_key, results in benchmark_data['by_combination'].items():
        report['metrics_by_combination'][combo_key] = calculate_metrics(results)
    
    return report


# Main execution
if __name__ == "__main__":
    # Load benchmark questions
    with open(
        'evaluation/benchmark_questions_with_results.json', 'r'
    ) as f:
        benchmark_json = json.load(f)
    
    test_cases = benchmark_json['benchmark_questions']
    
    # Run benchmark (use max_cases=2 for testing, None for full run)
    logger.info("Starting benchmark evaluation...")
    benchmark_data = run_benchmark(
        models=LLM_MODELS,
        agent_strategies=AGENT_STRATEGIES,
        test_cases=test_cases,
        max_cases=2  # Change to None for full evaluation
    )
    
    # Generate report
    logger.info("Generating report...")
    report = generate_report(benchmark_data)
    
    # Save results
    class CustomJSONEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, Decimal):
                return float(obj)
            if hasattr(obj, '__dict__'):
                return str(obj)
            return super().default(obj)
    
    results_file = 'evaluation/benchmark_results.json'
    with open(results_file, 'w') as f:
        json.dump(report, f, indent=2, cls=CustomJSONEncoder)
    
    logger.info(f"Results saved to {results_file}")
    
    # Print summary
    print("\n" + "="*80)
    print("BENCHMARK RESULTS SUMMARY")
    print("="*80)
    
    print("\nOverall Metrics:")
    print(f"  Execution Accuracy: "
          f"{report['overall_metrics']['execution_accuracy_score']:.2%}")
    print(f"  Exact Match: "
          f"{report['overall_metrics']['exact_match_score']:.2%}")
    print(f"  Total Cases: "
          f"{report['overall_metrics']['total_cases']}")
    
    print(f"\n{'='*80}")
    print("METRICS BY MODEL")
    print("="*80)
    for model, metrics in report['metrics_by_model'].items():
        print(f"\n{model}:")
        print(f"  Execution Accuracy: "
              f"{metrics['execution_accuracy_score']:.2%}")
        print(f"  Exact Match: {metrics['exact_match_score']:.2%}")
        print(f"  Total Cases: {metrics['total_cases']}")
    
    print(f"\n{'='*80}")
    print("METRICS BY AGENT STRATEGY")
    print("="*80)
    for agent, metrics in report['metrics_by_agent'].items():
        print(f"\n{agent}:")
        print(f"  Execution Accuracy: "
              f"{metrics['execution_accuracy_score']:.2%}")
        print(f"  Exact Match: {metrics['exact_match_score']:.2%}")
        print(f"  Total Cases: {metrics['total_cases']}")
    
    print(f"\n{'='*80}")
    print("METRICS BY MODEL + AGENT COMBINATION")
    print("="*80)
    for combo_key, metrics in report['metrics_by_combination'].items():
        model, agent = combo_key.split('|')
        print(f"\n{model} + {agent}:")
        print(f"  Execution Accuracy: "
              f"{metrics['execution_accuracy_score']:.2%}")
        print(f"  Exact Match: {metrics['exact_match_score']:.2%}")
        print(f"  Total Cases: {metrics['total_cases']}")
    
    print(f"\n{'='*80}\n")