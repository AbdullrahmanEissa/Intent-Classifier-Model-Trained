# Intent Classifier — Training & S3 Upload

## Cell 1: Imports
```python
import os
import boto3
import joblib
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
```

## Cell 2: Train & Save Model Locally
```python
X = ["hi", "hello", "how to reset password", "cancel my subscription", "great service"]
y = ["greeting", "greeting", "question", "complaint", "praise"]

pipeline = Pipeline([
    ("vect", CountVectorizer()),
    ("clf", MultinomialNB())
])
pipeline.fit(X, y)

os.makedirs("model/artifacts", exist_ok=True)
model_path = "model/artifacts/intent_model.pkl"
joblib.dump(pipeline, model_path)

print("Model saved as", model_path)
```

## Cell 3: Upload Artifact to S3
```python
s3 = boto3.client("s3", region_name="eu-north-1")
bucket = "sagemaker-model-registry-287238358062-eu-north-1"
s3_key = "model-artifacts/intent_model.pkl"

s3.upload_file(model_path, bucket, s3_key)
print("Uploaded to S3:", f"s3://{bucket}/{s3_key}")
```
