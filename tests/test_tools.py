"""Tests for the tool implementations."""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tools.calculator import calculate, calculate_statistics
from src.tools.code_executor import execute_python, validate_python_syntax
from src.tools.file_operations import read_file, write_file, list_files, SANDBOX_DIR


class TestCalculator:
    """Tests for the calculator tool."""

    def test_basic_arithmetic(self):
        """Test basic arithmetic operations."""
        result = calculate.invoke({"expression": "2 + 3"})
        assert "5" in result

        result = calculate.invoke({"expression": "10 - 4"})
        assert "6" in result

        result = calculate.invoke({"expression": "6 * 7"})
        assert "42" in result

        result = calculate.invoke({"expression": "15 / 3"})
        assert "5" in result

    def test_complex_expressions(self):
        """Test complex mathematical expressions."""
        result = calculate.invoke({"expression": "2 + 3 * 4"})
        assert "14" in result

        result = calculate.invoke({"expression": "(2 + 3) * 4"})
        assert "20" in result

        result = calculate.invoke({"expression": "2 ** 10"})
        assert "1024" in result

    def test_math_functions(self):
        """Test mathematical functions."""
        result = calculate.invoke({"expression": "sqrt(16)"})
        assert "4" in result

        result = calculate.invoke({"expression": "abs(-5)"})
        assert "5" in result

        result = calculate.invoke({"expression": "floor(3.7)"})
        assert "3" in result

        result = calculate.invoke({"expression": "ceil(3.2)"})
        assert "4" in result

    def test_constants(self):
        """Test mathematical constants."""
        result = calculate.invoke({"expression": "pi"})
        assert "3.14" in result

        result = calculate.invoke({"expression": "e"})
        assert "2.71" in result

    def test_error_handling(self):
        """Test error handling for invalid expressions."""
        result = calculate.invoke({"expression": "1 / 0"})
        assert "error" in result.lower() or "Error" in result

        result = calculate.invoke({"expression": "invalid"})
        assert "error" in result.lower() or "Error" in result

    def test_statistics(self):
        """Test statistics calculation."""
        result = calculate_statistics.invoke({"numbers": "1, 2, 3, 4, 5"})
        assert "mean" in result.lower()
        assert "3" in result  # Mean of 1,2,3,4,5


class TestCodeExecutor:
    """Tests for the code executor tool."""

    def test_basic_execution(self):
        """Test basic code execution."""
        result = execute_python.invoke({"code": "print('Hello')"})
        assert "Hello" in result

    def test_variable_assignment(self):
        """Test variable assignment and access."""
        result = execute_python.invoke({"code": "x = 42"})
        assert "42" in result or "x" in result

    def test_function_definition(self):
        """Test function definition and calling."""
        code = """
def add(a, b):
    return a + b
print(add(2, 3))
"""
        result = execute_python.invoke({"code": code})
        assert "5" in result

    def test_math_operations(self):
        """Test math module usage."""
        code = """
import math
print(math.sqrt(16))
"""
        result = execute_python.invoke({"code": code})
        assert "4" in result

    def test_syntax_error(self):
        """Test syntax error handling."""
        result = execute_python.invoke({"code": "print('unclosed"})
        assert "error" in result.lower() or "Error" in result

    def test_runtime_error(self):
        """Test runtime error handling."""
        result = execute_python.invoke({"code": "1 / 0"})
        assert "error" in result.lower() or "Error" in result

    def test_syntax_validation(self):
        """Test syntax validation."""
        result = validate_python_syntax.invoke({"code": "print('valid')"})
        assert "valid" in result.lower()

        result = validate_python_syntax.invoke({"code": "print('invalid"})
        assert "error" in result.lower() or "Error" in result


class TestFileOperations:
    """Tests for file operation tools."""

    def test_write_and_read(self, tmp_path):
        """Test writing and reading files."""
        # Temporarily change sandbox directory
        import src.tools.file_operations as fo
        original_sandbox = fo.SANDBOX_DIR
        fo.SANDBOX_DIR = tmp_path.resolve()

        try:
            # Write file
            result = write_file.invoke({
                "filepath": "test.txt",
                "content": "Hello, World!",
            })
            assert "Successfully" in result

            # Read file
            result = read_file.invoke({"filepath": "test.txt"})
            assert "Hello, World!" in result

        finally:
            fo.SANDBOX_DIR = original_sandbox

    def test_list_files(self, tmp_path):
        """Test listing files."""
        import src.tools.file_operations as fo
        original_sandbox = fo.SANDBOX_DIR
        fo.SANDBOX_DIR = tmp_path.resolve()

        try:
            # Create test files
            (tmp_path / "file1.txt").write_text("content1")
            (tmp_path / "file2.txt").write_text("content2")

            result = list_files.invoke({"directory": "."})
            assert "file1.txt" in result
            assert "file2.txt" in result

        finally:
            fo.SANDBOX_DIR = original_sandbox

    def test_path_traversal_prevention(self, tmp_path):
        """Test that path traversal is prevented."""
        import src.tools.file_operations as fo
        original_sandbox = fo.SANDBOX_DIR
        fo.SANDBOX_DIR = tmp_path.resolve()

        try:
            result = read_file.invoke({"filepath": "../../../etc/passwd"})
            assert "Access denied" in result or "error" in result.lower()

        finally:
            fo.SANDBOX_DIR = original_sandbox


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
