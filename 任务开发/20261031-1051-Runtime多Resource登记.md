# Runtime 支持多条 Resource

## 完成内容

- 资源页可「登记新资源」：同一 Dify Runtime 下挂 Workflow A/B/C
- 每条 Resource 可独立 API Key（覆盖 Runtime 级 Key）
- 可停用资源；测试页仅列出 active 资源
- Gateway 执行时合并 resource.metadata 凭证与 endpoint

## 验收

- integration/unit runtime 测试通过
