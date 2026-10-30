# 任务记录：修复 Next.js missing required error components

- 日期：2026-10-31
- 状态：已完成

## 原因

1. `next build` 产物与 `next dev --turbopack` 混用同一 `.next`，error 组件未正确挂载。
2. 旧 `next-server` 占住 `:3000`，新进程落到 `:3001`，浏览器仍打坏掉的 3000。

## 处理

- 清理 `.next`，杀掉旧进程，webpack 模式重启 `next dev -p 3000`
- `package.json`：默认 `dev` 去掉 turbopack；保留 `dev:turbo`；新增 `clean`
- 补齐 `src/app/app/error.tsx`、`src/app/app/not-found.tsx`

## 验收

| 路径 | 结果 |
| --- | --- |
| `/` `/app/workspace` `/app/demos` `/app/copilot` | HTTP 200，无 missing error components |

请浏览器硬刷新 `http://localhost:3000`。
