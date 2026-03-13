#!/bin/bash

# Daily execution script for Chicago Sports Summarizer
# Add to crontab: 0 14 * * * /path/to/run_daily.sh

cd "$(dirname "$0")/.."

# Activate virtual environment
source venv/bin/activate

# Run main script
python src/main.py

# Deactivate virtual environment
deactivate
