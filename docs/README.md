# fumadocs-ui-template

这是一个使用 [Create Fumadocs](https://github.com/fuma-nama/fumadocs) 生成的 Next.js 应用程序。

启动开发服务器：

```bash
bun run dev
```

在浏览器中打开 http://localhost:3000 查看结果。

## 探索

在项目中，你可以看到：

- `lib/source.ts`：内容源适配器（Content Source Adapter）的代码，[`loader()`](https://fumadocs.dev/docs/headless/source-api) 提供了访问内容的接口。
- `lib/layout.shared.tsx`：布局的共享选项，可选但建议保留。

| 路由                      | 描述                         |
| ------------------------- | ---------------------------- |
| `app/(home)`              | 着陆页及其他页面的路由组。   |
| `app/docs`                | 文档布局和页面。             |
| `app/api/search/route.ts` | 搜索功能的路由处理器（Route Handler）。 |

### Fumadocs MDX

已包含一个 `source.config.ts` 配置文件，你可以自定义不同的选项，例如 frontmatter 模式（Frontmatter Schema）。

阅读[简介](https://fumadocs.dev/docs/mdx)以获取更多详细信息。

## 了解更多

要了解更多关于 Next.js 和 Fumadocs 的信息，请查看以下资源：

- [Next.js 文档](https://nextjs.org/docs) - 了解 Next.js 的功能和 API。
- [学习 Next.js](https://nextjs.org/learn) - 交互式 Next.js 教程。
- [Fumadocs](https://fumadocs.dev) - 了解 Fumadocs。