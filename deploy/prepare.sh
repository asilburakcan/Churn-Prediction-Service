#!/bin/bash
set -e

if [ -f /home/ec2-user/Churn-Prediction-Service/.env ]; then
    cp /home/ec2-user/Churn-Prediction-Service/.env /tmp/churn-production.env
fi

rm -rf /home/ec2-user/Churn-Prediction-Service
mkdir -p /home/ec2-user/Churn-Prediction-Service