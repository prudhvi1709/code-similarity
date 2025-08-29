"""
Command-line interface for code similarity tool.
"""

import argparse
import sys
from pathlib import Path
from .similarity import calculate_similarity


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Calculate code similarity between Python files or directories"
    )
    
    parser.add_argument('path1', help='First file or directory path')
    parser.add_argument('path2', help='Second file or directory path')
    parser.add_argument('--threshold', '-t', type=float, default=0.0,
                       help='Minimum similarity threshold (0.0-1.0, default: 0.0)')
    parser.add_argument('--shingle-size', '-s', type=int, default=5,
                       help='Shingle size for tokenization (default: 5)')
    
    args = parser.parse_args()
    
    # Validate paths
    path1 = Path(args.path1)
    path2 = Path(args.path2)
    
    if not path1.exists():
        print(f"Error: Path does not exist: {path1}", file=sys.stderr)
        sys.exit(1)
    
    if not path2.exists():
        print(f"Error: Path does not exist: {path2}", file=sys.stderr)
        sys.exit(1)
    
    # Calculate similarity
    results = calculate_similarity(path1, path2, shingle_size=args.shingle_size)
    
    # Simple output
    if isinstance(results, list):
        # Multiple file comparisons
        filtered_results = [r for r in results if r.get('jaccard_similarity', 0) >= args.threshold]
        
        if not filtered_results:
            print(f"No similarities above threshold {args.threshold:.2f}")
            return
        
        print(f"Found {len(filtered_results)} file pairs with similarity >= {args.threshold:.2f}\n")
        print(f"{'File 1':<40} {'File 2':<40} {'Jaccard':<8} {'MinHash':<8}")
        print("-" * 100)
        
        for result in filtered_results:
            file1 = result.get('file1_relative', result.get('file1', ''))
            file2 = result.get('file2_relative', result.get('file2', ''))
            jaccard = result.get('jaccard_similarity', 0)
            minhash = result.get('minhash_similarity', 0)
            
            # Truncate long filenames
            file1_display = file1[:37] + "..." if len(file1) > 40 else file1
            file2_display = file2[:37] + "..." if len(file2) > 40 else file2
            
            print(f"{file1_display:<40} {file2_display:<40} {jaccard:<8.4f} {minhash:<8.4f}")
    else:
        # Single file comparison
        if results.get('jaccard_similarity', 0) >= args.threshold:
            print(f"Jaccard Similarity: {results.get('jaccard_similarity', 0):.4f}")
        else:
            print(f"No similarity above threshold {args.threshold:.2f}")


if __name__ == '__main__':
    main()
