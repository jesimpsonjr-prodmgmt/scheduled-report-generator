from setuptools import setup, find_packages

setup(
    name="scheduled-report-generator",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pandas>=2.0",
        "jinja2>=3.1",
        "schedule>=1.2",
        "requests>=2.31",
        "python-dotenv>=1.0",
        "click>=8.1",
        "rich>=13.0",
        "pyyaml>=6.0",
    ],
    entry_points={
        "console_scripts": [
            "report=src.cli:cli",
        ],
    },
    python_requires=">=3.10",
)
