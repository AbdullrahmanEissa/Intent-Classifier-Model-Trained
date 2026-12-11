Here is a GitHub `README.md` covering **Docker / Docker Desktop**, **kind (Kubernetes in Docker)**, and **Kubeflow Pipelines** on **Ubuntu** and **Windows** using official documentation links and commands.

```markdown
# Local MLOps Setup: Docker, kind, and Kubeflow Pipelines (Ubuntu & Windows)

This guide sets up **Docker / Docker Desktop**, **kind** (Kubernetes in Docker), and **Kubeflow Pipelines (KFP)** on **Ubuntu** and **Windows** using official sources.

> **Recommended Resources:** For local Kubeflow Pipelines clusters, allocate at least **8 CPUs** and **16 GB RAM** where possible.

---

## 1. Install Docker & Docker Desktop

### Ubuntu (Linux)
- **Official Docs:** [Install Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/) | [Docker Desktop on Linux](https://docs.docker.com/get-docker/desktop/)

Install Docker Engine via Docker's `apt` repository (or install Docker Desktop for Linux if you use a desktop environment and want the GUI):

```bash
# Update package index and install Docker Engine packages (after configuring Docker's apt repo)
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Verify service status and run test container
sudo systemctl status docker
sudo docker run hello-world

```

*(Optional)* Run `docker` commands without `sudo` by adding your user to the `docker` group and re-logging in:

```bash
sudo usermod -aG docker $USER

```

### Windows

* **Official Docs:** [Install Docker Desktop on Windows](https://docs.docker.com/desktop/setup/install/windows-install/)

1. Ensure **WSL 2** is enabled and you meet the Windows 10/11 64-bit hardware and virtualization requirements.
2. Download **Docker Desktop Installer** from the official Docker documentation and run `Docker Desktop Installer.exe` (interactively or via PowerShell/terminal).
3. Launch **Docker Desktop** from the Start menu and accept the subscription agreement.
4. Verify in PowerShell or Command Prompt:

```powershell
docker version
docker run hello-world

```

---

## 2. Install `kind` (Kubernetes in Docker)

* **Official Docs:** [kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)
* **Note:** Installing `kubectl` from the official Kubernetes documentation is recommended so you can inspect and manage your cluster.

### Ubuntu (Linux)

Using Go (if Go is installed):

```bash
go install sigs.k8s.io/kind@v0.33.0

```

Ensure `$(go env GOPATH)/bin` is in your `PATH`, or download a release binary / use your distro package manager per the [kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/).

### Windows

Using `winget` or Chocolatey (or via `go install` / release binary from the [kind Quick Start](https://kind.sigs.k8s.io/docs/user/quick-start/)):

```powershell
winget install Kubernetes.kind

```

Or with Chocolatey:

```powershell
choco install kind

```

### Create & Verify a `kind` Cluster (Ubuntu & Windows)

With Docker running:

```bash
kind create cluster
kubectl cluster-info --context kind-kind

```

---

## 3. Install Kubeflow Pipelines (on Ubuntu & Windows)

* **Official Docs:** [Kubeflow Pipelines Installation](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/)

Because Kubeflow Pipelines runs on top of Kubernetes, the deployment commands apply to your `kind` cluster on **both Ubuntu and Windows** (run in your Ubuntu terminal or a WSL 2 / Windows terminal configured with `kubectl` pointing to your `kind` cluster).

### Deploy Kubeflow Pipelines (Standalone / Dev Flavor)

```bash
export PIPELINE_VERSION=2.18.2
kubectl apply -k "[github.com/kubeflow/pipelines/manifests/kustomize/cluster-scoped-resources?ref=$PIPELINE_VERSION](https://github.com/kubeflow/pipelines/manifests/kustomize/cluster-scoped-resources?ref=$PIPELINE_VERSION)"
kubectl wait --for condition=established --timeout=60s crd/applications.app.k8s.io
kubectl apply -k "[github.com/kubeflow/pipelines/manifests/kustomize/env/dev?ref=$PIPELINE_VERSION](https://github.com/kubeflow/pipelines/manifests/kustomize/env/dev?ref=$PIPELINE_VERSION)"

```

*(Check the [Kubeflow Pipelines Installation guide](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/) for Kubernetes Native API mode, Pod-to-Pod TLS, or PostgreSQL evaluation options.)*

### Access the Kubeflow Pipelines UI

Wait roughly 3 minutes for components to become ready, then forward the UI service port:

```bash
kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8080:80

```

Open **`http://localhost:8080`** in your browser.

---

## Cleanup

To remove the local `kind` cluster when finished:

```bash
kind delete cluster

```

