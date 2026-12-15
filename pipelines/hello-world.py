from kfp import dsl, compiler


@dsl.component(base_image="python:3.11-slim")
def say_hello(name: str) -> str:
    hello_text = f"Hello, {name}!"
    print(hello_text)
    return hello_text


@dsl.pipeline(
    name="hello-world-pipeline",
    description="A simple Kubeflow Pipelines v2 hello-world example."
)
def hello_pipeline(recipient: str = "World") -> str:
    hello_task = say_hello(name=recipient)
    return hello_task.output


if __name__ == "__main__":
    compiler.Compiler().compile(
        pipeline_func=hello_pipeline,
        package_path="hello_world_pipeline.yaml"
    )
