"""
Utility script to visualize benchmark results in a readable format.
"""
import json
import sys
from pathlib import Path


def load_results(file_path='evaluation/benchmark_results.json'):
    """Load benchmark results from JSON file."""
    with open(file_path, 'r') as f:
        return json.load(f)


def print_section_header(title, width=80):
    """Print a formatted section header."""
    print("\n" + "=" * width)
    print(title.center(width))
    print("=" * width)


def print_metrics(metrics, indent=2):
    """Print metrics in a formatted way."""
    spaces = " " * indent
    print(f"{spaces}Execution Accuracy: "
          f"{metrics['execution_accuracy_score']:.2%}")
    print(f"{spaces}Exact Match: {metrics['exact_match_score']:.2%}")
    print(f"{spaces}Total Cases: {metrics['total_cases']}")
    
    if 'metrics_by_level' in metrics and metrics['metrics_by_level']:
        print(f"\n{spaces}By Difficulty Level:")
        for level, level_metrics in metrics['metrics_by_level'].items():
            print(f"{spaces}  {level}:")
            print(f"{spaces}    Execution Accuracy: "
                  f"{level_metrics['execution_accuracy_score']:.2%}")
            print(f"{spaces}    Exact Match: "
                  f"{level_metrics['exact_match_score']:.2%}")
            print(f"{spaces}    Cases: {level_metrics['total_cases']}")


def print_comparison_table(results, dimension='model'):
    """
    Print a comparison table for models or agents.
    
    Args:
        results: dict of results by model or agent
        dimension: 'model' or 'agent'
    """
    print(f"\n{'Name':<30} {'Exec Acc':<12} {'Exact Match':<12} {'Cases':<8}")
    print("-" * 62)
    
    # Sort by execution accuracy
    sorted_items = sorted(
        results.items(),
        key=lambda x: x[1]['execution_accuracy_score'],
        reverse=True
    )
    
    for name, metrics in sorted_items:
        exec_acc = f"{metrics['execution_accuracy_score']:.2%}"
        exact_match = f"{metrics['exact_match_score']:.2%}"
        cases = str(metrics['total_cases'])
        print(f"{name:<30} {exec_acc:<12} {exact_match:<12} {cases:<8}")


def print_detailed_errors(results, max_errors=10):
    """Print detailed information about failed test cases."""
    print_section_header("DETAILED ERROR ANALYSIS")
    
    errors = [r for r in results if not r['result_correct'] or r['error']]
    
    if not errors:
        print("\nNo errors found! All tests passed.")
        return
    
    print(f"\nTotal errors: {len(errors)}")
    print(f"Showing first {min(max_errors, len(errors))} errors:\n")
    
    for i, error in enumerate(errors[:max_errors], 1):
        print(f"\n--- Error {i} ---")
        print(f"Test ID: {error['test_id']}")
        print(f"Model: {error['model']}")
        print(f"Agent: {error['agent']}")
        
        if error['error']:
            print(f"Error Message: {error['error']}")
        else:
            print(f"SQL Correct: {error['sql_correct']}")
            print(f"Result Correct: {error['result_correct']}")
            if error['generated_sql']:
                print(f"\nGenerated SQL:\n{error['generated_sql']}")
            if error['expected_sql']:
                print(f"\nExpected SQL:\n{error['expected_sql']}")


def main():
    """Main function to display results."""
    results_file = 'evaluation/benchmark_results.json'
    
    if not Path(results_file).exists():
        print(f"Error: {results_file} not found.")
        print("Run eval.py first to generate results.")
        sys.exit(1)
    
    print("Loading results...")
    report = load_results(results_file)
    
    # Overall summary
    print_section_header("OVERALL BENCHMARK RESULTS")
    print_metrics(report['overall_metrics'])
    
    # Results by model
    print_section_header("RESULTS BY LLM MODEL")
    print_comparison_table(report['metrics_by_model'], 'model')
    
    print("\nDetailed metrics by model:")
    for model, metrics in report['metrics_by_model'].items():
        print(f"\n{model}:")
        print_metrics(metrics, indent=2)
    
    # Results by agent
    print_section_header("RESULTS BY AGENT STRATEGY")
    print_comparison_table(report['metrics_by_agent'], 'agent')
    
    print("\nDetailed metrics by agent:")
    for agent, metrics in report['metrics_by_agent'].items():
        print(f"\n{agent}:")
        print_metrics(metrics, indent=2)
    
    # Results by combination
    print_section_header("RESULTS BY MODEL + AGENT COMBINATION")
    print(f"\n{'Combination':<50} {'Exec Acc':<12} {'Exact Match':<12}")
    print("-" * 74)
    
    sorted_combos = sorted(
        report['metrics_by_combination'].items(),
        key=lambda x: x[1]['execution_accuracy_score'],
        reverse=True
    )
    
    for combo_key, metrics in sorted_combos:
        model, agent = combo_key.split('|')
        combo_name = f"{model} + {agent}"
        exec_acc = f"{metrics['execution_accuracy_score']:.2%}"
        exact_match = f"{metrics['exact_match_score']:.2%}"
        print(f"{combo_name:<50} {exec_acc:<12} {exact_match:<12}")
    
    # Error analysis
    if 'detailed_results' in report:
        print_detailed_errors(report['detailed_results'], max_errors=5)
    
    print("\n" + "=" * 80 + "\n")


if __name__ == "__main__":
    main()
