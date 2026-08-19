#!/bin/bash
set -e

systemctl restart churn-service
systemctl enable churn-service
