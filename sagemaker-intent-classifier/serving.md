cat << 'EOF' > sagemaker-intent-classifier/serving.md
# Intent Classifier — SageMaker Serving & Endpoint Deployment

## Cell 1: Create `inference.py`
```python
import os

os.makedirs("model/code", exist_ok=True)

inference_code = """import joblib
import json
import os


def model_fn(model_dir):
    model_path = os.path.join(model_dir, "intent_model.pkl")
    model = joblib.load(model_path)
    return model


def input_fn(request_body, request_content_type):
    if request_content_type != "application/json":
        raise ValueError("Only application/json supported")

    data = json.loads(request_body)
    return data["instances"]


def predict_fn(input_data, model):
    predictions = model.predict(input_data)
    return predictions


def output_fn(prediction, content_type):
    return json.dumps({"predictions": prediction.tolist()})
"""

with open("model/code/inference.py", "w") as f:
    f.write(inference_code)

print("Saved model/code/inference.py")
```

## Cell 2: Package `model.tar.gz` & Upload to S3
```python
import tarfile
import boto3

with tarfile.open("model.tar.gz", "w:gz") as tar:
    tar.add("model/artifacts/intent_model.pkl", arcname="intent_model.pkl")
    tar.add("model/code/inference.py", arcname="code/inference.py")

s3 = boto3.client("s3", region_name="eu-north-1")
bucket = "sagemaker-model-registry-287238358062-eu-north-1"
s3_key = "model-artifacts/model.tar.gz"

s3.upload_file("model.tar.gz", bucket, s3_key)
model_s3_uri = f"s3://{bucket}/{s3_key}"
print("Uploaded to S3:", model_s3_uri)
```

## Cell 3: Deploy SageMaker Real-Time Endpoint
```python
import sagemaker
from sagemaker.sklearn.model import SKLearnModel

role = sagemaker.get_execution_role()

sklearn_model = SKLearnModel(
    model_data=model_s3_uri,
    role=role,
    entry_point="inference.py",
    source_dir="model/code",
    framework_version="1.2-1",
    py_version="py3"
)

predictor = sklearn_model.deploy(
    initial_instance_count=1,
    instance_type="ml.t2.medium",
    endpoint_name="intent-classifier-endpoint"
)

print("Endpoint deployed:", predictor.endpoint_name)
```

## Cell 4: Invoke Endpoint
```python
import json
import boto3

runtime = boto3.client("sagemaker-runtime", region_name="eu-north-1")

response = runtime.invoke_endpoint(
    EndpointName="intent-classifier-endpoint",
    ContentType="application/json",
    Body=json.dumps({"instances": ["hello", "cancel my subscription"]})
)

print(response["Body"].read().decode("utf-8"))
```

## Cell 5: Clean Up Endpoint
```python
predictor.delete_endpoint()
```
EOF
