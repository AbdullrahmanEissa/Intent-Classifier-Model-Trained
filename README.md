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
* **Note:** Installing `kubectl` from the [official Kubernetes documentation](https://kubernetes.io/docs/tasks/tools/) is required to deploy manifests and inspect your cluster.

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

### Create & Verify Your `kind` Cluster (Required Before Step 3)

Make sure Docker is running, then create the cluster and confirm `kubectl` is connected to it:

```bash
kind create cluster
kubectl config current-context
kubectl get nodes

```

Expected output: `kubectl config current-context` returns `kind-kind`, and `kubectl get nodes` shows the control-plane node in `Ready` status.

---

## 3. Install Kubeflow Pipelines (on Ubuntu & Windows)

* **Official Docs:** [Kubeflow Pipelines Installation](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/)

Because Kubeflow Pipelines runs on top of Kubernetes, the deployment commands apply to your `kind` cluster on **both Ubuntu and Windows** (run in your Ubuntu terminal or a WSL 2 / Windows terminal where `kubectl` points to `kind-kind`).

### Deploy Kubeflow Pipelines (Standalone / Dev Flavor)

> **Important:** Make sure your `kind` cluster is already created and running (see Step 2) before running these commands, otherwise `kubectl` will fail with `connection to the server localhost:8080 was refused`.

```bash
export PIPELINE_VERSION=2.18.2
kubectl apply -k "https://github.com/kubeflow/pipelines/manifests/kustomize/cluster-scoped-resources?ref=$PIPELINE_VERSION"
kubectl wait --for condition=established --timeout=60s crd/applications.app.k8s.io
kubectl apply -k "https://github.com/kubeflow/pipelines/manifests/kustomize/env/dev?ref=$PIPELINE_VERSION"
```

*(Check the [Kubeflow Pipelines Installation guide](https://www.kubeflow.org/docs/components/pipelines/operator-guides/installation/) for Kubernetes Native API mode, Pod-to-Pod TLS, or PostgreSQL evaluation options.)*

### Access the Kubeflow Pipelines UI

Wait roughly 3 minutes for all pods in the `kubeflow` namespace to reach `Running` or `Completed` status:

```bash
kubectl get pods -n kubeflow

```

Once ready, forward the UI service port (keep this terminal open):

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

# Kubeflow Pipelines on Kind — Common Issues & Fixes

### 1. Linux `inotify` Limits (`too many open files`)
**Cause:** Running multiple Kubeflow pods exceeds default Linux file watcher limits.  
**Fix:** Run before creating the cluster (and after a system reboot):
```bash
sudo sysctl fs.inotify.max_user_watches=524288
sudo sysctl fs.inotify.max_user_instances=512
```

---

### 2. Initial `Init:0/1` & `CrashLoopBackOff` During Startup
**Cause:** Dependent pods wait for large images (`mysql` and `seaweedfs`) to finish downloading.  
**Fix:** Wait 5–10 minutes for `mysql` and `seaweedfs` to reach `1/1 Running`; dependent pods will recover automatically.

---

### 3. `ml-pipeline-ui` Stuck in `CreateContainerConfigError` (`signing-secret` missing)
**Cause:** Slow image pulls cause `ml-pipeline-ui-signing-key-init` job to exceed its deadline before creating the secret.  
**Fix:** Generate and patch the secret manually, then restart the UI:
```bash
kubectl patch secret ml-pipeline-ui-tensorboard-proxy -n kubeflow \
  -p "{\"data\":{\"signing-secret\":\"\$(openssl rand -base64 32 | tr -d '\n')\"}}"

kubectl rollout restart deployment/ml-pipeline-ui -n kubeflow
```

---

### 4. `ml-pipeline` Keeps Restarting (`Startup probe failed: HTTP 404`)
**Cause:** In KFP `2.18.2` (`env/dev`), the default HTTP health check path returns `404` on the `:master` API server image.  
**Fix:** Switch `ml-pipeline` probes to a TCP check on port `8888`, then restart the UI:
```bash
kubectl patch deployment ml-pipeline -n kubeflow --type='json' -p='[
  {"op": "replace", "path": "/spec/template/spec/containers/0/startupProbe", "value": {"tcpSocket": {"port": 8888}, "initialDelaySeconds": 10, "periodSeconds": 5, "failureThreshold": 30}},
  {"op": "replace", "path": "/spec/template/spec/containers/0/livenessProbe", "value": {"tcpSocket": {"port": 8888}, "initialDelaySeconds": 15, "periodSeconds": 10}},
  {"op": "replace", "path": "/spec/template/spec/containers/0/readinessProbe", "value": {"tcpSocket": {"port": 8888}, "initialDelaySeconds": 10, "periodSeconds": 5}}
]'

kubectl rollout restart deployment/ml-pipeline-ui -n kubeflow
```

---

### 5. Pods Stuck in `Unknown` or `CreateContainerError` After Reboot
**Cause:** Rebooting the host leaves orphaned container sandboxes inside Kind and resets `sysctl` limits.  
**Fix:** Re-apply `inotify` limits and force-delete all pods so Deployments recreate them cleanly:
```bash
sudo sysctl fs.inotify.max_user_watches=524288
sudo sysctl fs.inotify.max_user_instances=512

kubectl delete pods --all -n kubeflow --force --grace-period=0
```

---

### 6. Access the UI
```bash
kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8080:80
```
Open `http://localhost:8080`.
