from kfp import dsl, compiler
from kfp.dsl import Input, Output, Dataset, Model, Metrics, ClassificationMetrics


@dsl.component(
    base_image="python:3.11-slim",
    packages_to_install=["pandas==2.2.2", "scikit-learn==1.5.0"]
)
def load_data(dataset_out: Output[Dataset]):
    import pandas as pd
    from sklearn.datasets import load_iris

    iris = load_iris(as_frame=True)
    df = iris.frame
    df.to_csv(dataset_out.path, index=False)


@dsl.component(
    base_image="python:3.11-slim",
    packages_to_install=["pandas==2.2.2", "scikit-learn==1.5.0"]
)
def split_data(
    dataset_in: Input[Dataset],
    train_data: Output[Dataset],
    test_data: Output[Dataset],
    test_size: float = 0.2,
    random_state: int = 42,
):
    import pandas as pd
    from sklearn.model_selection import train_test_split

    df = pd.read_csv(dataset_in.path)
    train_df, test_df = train_test_split(
        df, test_size=test_size, random_state=random_state, stratify=df["target"]
    )
    train_df.to_csv(train_data.path, index=False)
    test_df.to_csv(test_data.path, index=False)


@dsl.component(
    base_image="python:3.11-slim",
    packages_to_install=["pandas==2.2.2", "scikit-learn==1.5.0", "joblib==1.4.2"]
)
def train_model(
    train_data: Input[Dataset],
    model_out: Output[Model],
    n_estimators: int = 100,
    random_state: int = 42,
):
    import joblib
    import pandas as pd
    from sklearn.ensemble import RandomForestClassifier

    train_df = pd.read_csv(train_data.path)
    X_train = train_df.drop(columns=["target"])
    y_train = train_df["target"]

    clf = RandomForestClassifier(n_estimators=n_estimators, random_state=random_state)
    clf.fit(X_train, y_train)

    model_out.metadata["framework"] = "scikit-learn"
    joblib.dump(clf, model_out.path)


@dsl.component(
    base_image="python:3.11-slim",
    packages_to_install=["pandas==2.2.2", "scikit-learn==1.5.0", "joblib==1.4.2"]
)
def evaluate_model(
    test_data: Input[Dataset],
    model_in: Input[Model],
    metrics: Output[Metrics],
    cm_metrics: Output[ClassificationMetrics],
):
    import joblib
    import pandas as pd
    from sklearn.metrics import accuracy_score, confusion_matrix

    test_df = pd.read_csv(test_data.path)
    X_test = test_df.drop(columns=["target"])
    y_test = test_df["target"]

    clf = joblib.load(model_in.path)
    y_pred = clf.predict(X_test)

    acc = accuracy_score(y_test, y_pred)
    metrics.log_metric("accuracy", float(acc))

    cm = confusion_matrix(y_test, y_pred).tolist()
    cm_metrics.log_confusion_matrix(["setosa", "versicolor", "virginica"], cm)


@dsl.pipeline(
    name="iris-classification-pipeline",
    description="Official end-to-end Iris classification pipeline using KFP v2 DSL."
)
def iris_pipeline(
    test_size: float = 0.2,
    n_estimators: int = 100,
    random_state: int = 42,
):
    load_task = load_data()
    split_task = split_data(
        dataset_in=load_task.outputs["dataset_out"],
        test_size=test_size,
        random_state=random_state,
    )
    train_task = train_model(
        train_data=split_task.outputs["train_data"],
        n_estimators=n_estimators,
        random_state=random_state,
    )
    evaluate_model(
        test_data=split_task.outputs["test_data"],
        model_in=train_task.outputs["model_out"],
    )


if __name__ == "__main__":
    compiler.Compiler().compile(
        pipeline_func=iris_pipeline,
        package_path="iris_classification_pipeline.yaml"
    )
