# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "datasketch",
#     "pandas",
#     "platformdirs",
#     "python-dotenv",
# ]
# ///

import ast
import dotenv
import os
import pandas as pd
import tokenize
from datasketch import MinHash
from io import BytesIO
from platformdirs import user_data_dir

dotenv.load_dotenv()
root = user_data_dir("tds-sep-24-project-2", "tds")


class RemoveDocstrings(ast.NodeTransformer):

    def visit_node(self, node):
        node.body = self._remove_docstring(node.body)
        # Remove standalone string expressions, which are practically like comments
        node.body = [
            stmt
            for stmt in node.body
            if not (
                isinstance(stmt, ast.Expr)
                and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, str)
            )
        ]
        return node

    def _remove_docstring(self, body):
        if len(body) and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]
        return body

    visit_Module = visit_node
    visit_FunctionDef = visit_node
    visit_AsyncFunctionDef = visit_node
    visit_ClassDef = visit_node


def strip_docstrings(code):
    tree = ast.parse(code)
    tree = RemoveDocstrings().visit(tree)
    return ast.unparse(tree)


def get_tokens(code):
    tokens = tokenize.tokenize(BytesIO(code.encode("utf-8")).readline)
    return [tok.string for tok in tokens]


def get_shingles(tokens, n=5):
    return [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def get_top_matches(group):
    top_10 = group.nlargest(10, "jaccard")
    result = {
        "max_jaccard": group["jaccard"].max(),
        "mean_jaccard": top_10["jaccard"].mean(),
        **{f"similar_{i+1}": b for i, b in enumerate(top_10["other"])},
        **{f"jaccard_{i+1}": j for i, j in enumerate(top_10["jaccard"])},
    }
    return pd.Series(result)


def get_similarity(root, time, shingle_size):
    minhashes = {}
    for dir in os.listdir(root):
        if not os.path.isdir(os.path.join(root, dir)):
            continue
        script = os.path.join(root, dir, "autolysis.py")
        if not os.path.exists(script):
            continue
        with open(script, "rb") as f:
            code = f.read()
        code = strip_docstrings(code)
        words = get_tokens(code)
        if len(words) < 10:
            continue
        minhashes[dir] = MinHash()
        for shingle in get_shingles(words, n=shingle_size):
            minhashes[dir].update(shingle.encode("utf-8"))

    jaccard = []
    for dir_id in minhashes:
        for dir_other in minhashes:
            if dir_id == dir_other or time[dir_id] < time[dir_other]:
                continue
            jaccard.append((dir_id, dir_other, minhashes[dir_id].jaccard(minhashes[dir_other])))
    pairwise = pd.DataFrame(jaccard, columns=["id", "other", "jaccard"])
    similarity = (
        pairwise.groupby("id").apply(get_top_matches, include_groups=False).unstack()
    )
    return pairwise, similarity


# CLI wrapper functions for simplified interface
from pathlib import Path
from typing import Union, List, Dict

def process_file(file_path: Union[str, Path], shingle_size: int = 5) -> MinHash:
    """Process a single file."""
    with open(file_path, "rb") as f:
        code = f.read()
    code = strip_docstrings(code)
    words = get_tokens(code)
    minhash = MinHash()
    for shingle in get_shingles(words, n=shingle_size):
        minhash.update(shingle.encode("utf-8"))
    return minhash

def compare_files(file1: Union[str, Path], file2: Union[str, Path], shingle_size: int = 5) -> Dict:
    """Compare two files."""
    minhash1 = process_file(file1, shingle_size)
    minhash2 = process_file(file2, shingle_size)
    jaccard_sim = minhash1.jaccard(minhash2)
    return {'jaccard_similarity': jaccard_sim, 'minhash_similarity': jaccard_sim}

def get_python_files(directory: Union[str, Path]) -> List[Path]:
    """Get all Python files from a directory."""
    directory = Path(directory)
    if directory.is_file():
        return [directory] if directory.suffix == '.py' else []
    return sorted(directory.rglob('*.py'))

def compare_directories(dir1: Union[str, Path], dir2: Union[str, Path], shingle_size: int = 5) -> List[Dict]:
    """Compare all Python files between two directories."""
    files1 = get_python_files(dir1)
    files2 = get_python_files(dir2)
    results = []
    for file1 in files1:
        for file2 in files2:
            similarity = compare_files(file1, file2, shingle_size)
            result = {
                'file1': str(file1),
                'file2': str(file2),
                'file1_relative': str(file1.relative_to(Path(dir1))),
                'file2_relative': str(file2.relative_to(Path(dir2))),
                **similarity
            }
            results.append(result)
    results.sort(key=lambda x: x.get('jaccard_similarity', 0), reverse=True)
    return results

def calculate_similarity(path1: Union[str, Path], path2: Union[str, Path], shingle_size: int = 5):
    """Calculate similarity between files or directories."""
    path1, path2 = Path(path1), Path(path2)
    if path1.is_file() and path2.is_file():
        return compare_files(path1, path2, shingle_size)
    elif path1.is_dir() and path2.is_dir():
        return compare_directories(path1, path2, shingle_size)
    elif path1.is_file() and path2.is_dir():
        results = []
        for file2 in get_python_files(path2):
            similarity = compare_files(path1, file2, shingle_size)
            results.append({
                'file1': str(path1), 'file2': str(file2),
                'file2_relative': str(file2.relative_to(path2)), **similarity
            })
        return sorted(results, key=lambda x: x.get('jaccard_similarity', 0), reverse=True)
    elif path1.is_dir() and path2.is_file():
        results = []
        for file1 in get_python_files(path1):
            similarity = compare_files(file1, path2, shingle_size)
            results.append({
                'file1': str(file1), 'file2': str(path2),
                'file1_relative': str(file1.relative_to(path1)), **similarity
            })
        return sorted(results, key=lambda x: x.get('jaccard_similarity', 0), reverse=True)

if __name__ == "__main__":
    submissions = pd.read_csv(os.environ["SUBMISSION_URL"])
    submissions["id"] = submissions[submissions.columns[1]].str.split("@").str[0]
    submissions["time"] = pd.to_datetime(submissions[submissions.columns[0]])
    time = submissions[["id", "time"]].set_index("id")["time"].to_dict()
    pairwise, similarity = get_similarity(root, time, shingle_size=5)
    pairwise.to_csv(os.path.join(root, "pairwise.csv"), index=False)
    similarity.to_csv(os.path.join(root, "similarity.csv"))