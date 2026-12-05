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

