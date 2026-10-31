# Docker 内 localhost 映射到宿主机网关

## 问题

用户填写 `http://localhost/v1/workflows/run`（本机浏览器可达），API 容器内访问容器自身导致 Connection refused。

## 方案

- 新增 `adapters/runtime/host_url.py`：容器内将 localhost/127.0.0.1 映射为 `WORKOS_DOCKER_HOST_GATEWAY`（默认 `172.17.0.1`）。
- 路径不改写；配置地址仍为用户输入；健康结果展示配置地址与实际出站。
- compose 设置 `WORKOS_REWRITE_LOCALHOST=1`。

## 验收

容器内 health：`healthy=True`，`endpoint=…localhost…/workflows/run`，`request_url=…172.17.0.1…/workflows/run`，HTTP 405 视为连通。
