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
with tarfile.open("model.tar.gz", "w:gz") as tar:
    tar.add("model/artifacts/intent_model.pkl", arcname="intent_model.pkl")
    tar.add("inference.py", arcname="code/inference.py")
```
