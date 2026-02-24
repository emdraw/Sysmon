from setuptools import setup, find_packages

setup(
    name="sysmon",
    version="0.1.0",
    description="A Python-based terminal tool for real-time system resource monitoring",
    author="System Resource Monitor Team",
    packages=find_packages(),
    install_requires=[
        "psutil>=5.9.0",
        "rich>=13.0.0",
        "platformdirs>=3.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "hypothesis>=6.0.0",
            "pytest-mock>=3.0.0",
            "coverage>=7.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "sysmon=sysmon.cli:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: System :: Monitoring",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
