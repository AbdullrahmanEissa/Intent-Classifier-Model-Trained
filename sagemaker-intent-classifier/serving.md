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
import sagemaker
from sagemaker.sklearn.model import SKLearnModel

model = SKLearnModel(
    model_data="s3://sagemaker-model-registry-287238358062-eu-north-1/model-artifacts/model.tar.gz",
    role=sagemaker.get_execution_role(),
    entry_point="inference.py",
    framework_version="1.2-1",
    py_version="py3"
)

predictor = model.deploy(
    instance_type="ml.t2.medium",
    initial_instance_count=1
)

print("Endpoint Name:", predictor.endpoint_name)
```
