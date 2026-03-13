#!/bin/bash

echo "=========================================="
echo "Chicago Sports Summarizer - Setup"
echo "=========================================="

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Check if Python 3.14 and warn
if [[ $python_version == 3.14* ]]; then
    echo "WARNING: Python 3.14 detected. Some packages may not have pre-built wheels."
    echo "Consider using Python 3.11 or 3.12 for better compatibility."
    echo "Continuing anyway..."
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
else
    echo "Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip and install build tools first
echo "Upgrading pip and installing build tools..."
pip install --upgrade pip setuptools wheel

# Install PyTorch first (required for sentence-transformers)
echo "Installing PyTorch..."
pip install torch --index-url https://download.pytorch.org/whl/cpu

# Install other dependencies
echo "Installing remaining dependencies..."
pip install -r requirements.txt --no-deps
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "Please edit .env file with your API keys"
else
    echo ".env file already exists"
fi

# Create necessary directories
echo "Creating data directories..."
mkdir -p data/summaries data/feedback logs

# Initialize database
echo "Initializing database..."
python3 -c "from src.storage.database import init_db; init_db()"

# Load topics into database
echo "Loading topics into database..."
python3 -c "
from src.storage.database import init_db, get_session, Topic
import yaml

engine = init_db()
session = get_session(engine)

with open('config/topics.yaml', 'r') as f:
    config = yaml.safe_load(f)

for topic_data in config['topics']:
    existing = session.query(Topic).filter_by(name=topic_data['name']).first()
    if not existing:
        topic = Topic(name=topic_data['name'], description=topic_data['description'])
        session.add(topic)

session.commit()
session.close()
print('Topics loaded successfully')
"

echo "=========================================="
echo "Setup completed successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python src/main.py"
echo ""
