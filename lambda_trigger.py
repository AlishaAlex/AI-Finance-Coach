"""
lambda_trigger.py
-----------------
AWS Lambda function triggered by S3 PUT events.
Invokes the ingestion pipeline when a new CSV is uploaded to the
configured S3 bucket, achieving < 10 second end-to-end latency.

Deploy: zip this file with app/ and requirements.txt, upload to Lambda.
Trigger: S3 → Event notification → PUT → this function
"""

import json
import urllib.parse
from app.services.ingestion import run_ingestion


def handler(event, context):
    """
    Lambda handler invoked on S3 PUT events.

    Event structure (from S3):
    {
        "Records": [{
            "s3": {
                "bucket": {"name": "finance-coach-data"},
                "object": {"key": "uploads/transactions_2024_01.csv"}
            }
        }]
    }
    """
    results = []

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        print(f"[lambda] Triggered by s3://{bucket}/{key}")

        try:
            result = run_ingestion(bucket=bucket, key=key)
            results.append(result)
            print(f"[lambda] Success: {result}")
        except Exception as e:
            error_msg = f"[lambda] Failed for s3://{bucket}/{key}: {str(e)}"
            print(error_msg)
            results.append({"status": "error", "key": key, "error": str(e)})

    return {
        "statusCode": 200,
        "body": json.dumps({"processed": results}),
    }
