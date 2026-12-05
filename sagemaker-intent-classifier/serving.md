# Creating Inferenct API
```python
import os
import json
import joblib


def model_fn(model_dir):
    return joblib.load(os.path.join(model_dir, "intent_model.pkl"))


def input_fn(request_body, request_content_type):
    if request_content_type != "application/json":
        raise ValueError("Only application/json supported")
    return json.loads(request_body)["instances"]


def predict_fn(input_data, model):
    return model.predict(input_data)


def output_fn(prediction, content_type):
    return json.dumps({"predictions": prediction.tolist()})
```

# Creating tar.gz Packaging The Model and THe inferency.py api
```python
import tarfile
with tarfile.open("model.tar.gz", "w:gz") as tar:
    tar.add("model/artifacts/intent_model.pkl", arcname="intent_model.pkl")
    tar.add("inference.py", arcname="code/inference.py")
```

#Deploy.py
```python
from sagemaker.core import image_uris
from sagemaker.serve import ModelBuilder
from sagemaker.train.configs import SourceCode

role = "arn:aws:iam::287238358062:role/SageMakerDomainExecutionRole"
s3_model_uri = "s3://sagemaker-model-registry-287238358062-eu-north-1/model-artifacts/model.tar.gz"

# Retrieve the official AWS Scikit-Learn inference image for eu-north-1
sklearn_image = image_uris.retrieve(
    framework="sklearn",
    region="eu-north-1",
    version="1.2-1",
    py_version="py3",
    instance_type="ml.t2.medium",
    image_scope="inference",
)

# Point to your directory containing inference.py
inference_source = SourceCode(
    source_dir=".",
    entry_script="inference.py",
)

# Build and deploy using ModelBuilder
model_builder = ModelBuilder(
    image_uri=sklearn_image,
    s3_model_data_url=s3_model_uri,
    source_code=inference_source,
    role_arn=role,
)

model = model_builder.build()
endpoint = model_builder.deploy(
    endpoint_name="intent-classifier-endpoint",
    instance_type="ml.t2.medium",
    initial_instance_count=1,
)

print("Endpoint deployed:", endpoint.endpoint_name)
```
