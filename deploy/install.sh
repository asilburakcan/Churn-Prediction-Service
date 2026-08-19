#!/bin/bash
set -e

cd /home/ec2-user/Churn-Prediction-Service

rm -rf venv

python3.12 -m venv venv

source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

chown -R ec2-user:ec2-user /home/ec2-user/Churn-Prediction-Service
