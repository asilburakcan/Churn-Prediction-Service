#!/bin/bash
set -e

cd /home/ec2-user/Churn-Prediction-Service

if [ -f /tmp/churn-production.env ]; then
    cp /tmp/churn-production.env .env
    rm -f /tmp/churn-production.env
fi

if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

chown -R ec2-user:ec2-user /home/ec2-user/Churn-Prediction-Service