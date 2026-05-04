---
title: "文档说明"
description: "Voicebox 文档开发指南"
---

本目录包含 Voicebox 的文档，基于 [Fumadocs](https://fumadocs.dev) 构建。

## 开发

### 本地运行

在 `docs/` 目录下执行：

```bash
bun install
bun run dev
```

文档将在 `http://localhost:3000` 上可用。

### 结构

- `content/docs/overview/` — 面向用户的指南（安装、快速入门、功能详解）
- `content/docs/developer/` — 架构、后端内部机制及贡献者指南
- `content/docs/api-reference/` — 从后端的 OpenAPI 模式自动生成
- `content/docs/index.mdx` — 着陆页
- `public/` — 静态资源（图片、截图、视频）

### 编写文档

- 所有文档页面均使用 `.mdx` 文件
- 导航由 `content/docs/meta.json` 文件生成
- 可用的 Fumadocs 组件：`Callout`、`Cards` / `Card`、`Tabs` / `Tab`、`Steps` / `Step`、`Accordion` / `AccordionGroup`、`Files` / `Folder` / `File`
- `api-reference/` 下的 API 参考页面从后端的 OpenAPI 模式重新生成——请勿手动编辑

## 部署

当变更合并到 `main` 分支时，文档将自动部署。