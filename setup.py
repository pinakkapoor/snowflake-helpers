from setuptools import setup, find_packages

setup(
    name='snowflake-helpers',
    version='0.2.0',
    packages=find_packages(),
    install_requires=[
        'snowflake-connector-python>=2.3.0',
        'pandas>=1.0',
        'jinja2>=2.11',
    ],
    python_requires='>=3.7',
    author='Pinak Kapoor',
    description='utility wrappers for common snowflake operations',
)
