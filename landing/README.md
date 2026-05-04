# Voicebox Landing Page（落地页）

voicebox.sh 的落地页——一个基于 Next.js 16 的现代应用。

## 技术栈

- **Next.js 16**（含 App Router（应用路由器））
- **Bun**（用于包管理）
- **Tailwind CSS**（搭配 shadcn/ui 组件）
- **TypeScript**（严格模式）
- **Railway**（可部署）

## 快速开始

### 前置条件

- 已安装 Bun（[bun.sh](https://bun.sh)）

### 安装

```bash
cd landing
bun install
```

### 开发

```bash
bun run dev
```

打开 [http://localhost:3000](http://localhost:3000) 查看落地页。

### 构建

```bash
bun run build
```

### 生产环境

```bash
bun run start
```

## 配置

### 更新下载链接

编辑 `src/lib/constants.ts` 以更新：
- `LATEST_VERSION` - 当前发布版本
- `DOWNLOAD_LINKS` - GitHub Release（发布版本）下载链接
- `GITHUB_REPO` - 仓库 URL

### 更新 GitHub 用户名

将 `src/lib/constants.ts` 中的 `USERNAME` 替换为你的实际 GitHub 用户名。

## 部署到 Railway

1. 将你的 GitHub 仓库连接到 Railway
2. Railway 会自动检测 `nixpacks.toml`
3. 将根目录设置为 `landing/`
4. Railway 会自动执行以下操作：
   - 使用 `bun install` 安装依赖
   - 使用 `bun run build` 构建
   - 使用 `bun run start` 启动
5. 在 Railway 设置中配置自定义域名 `voicebox.sh`

## 项目结构

```
landing/
├── src/
│   ├── app/
│   │   ├── layout.tsx      # 根布局（含元数据）
│   │   ├── page.tsx        # 落地页
│   │   └── globals.css     # 全局样式
│   ├── components/
│   │   ├── Header.tsx      # 顶部导航
│   │   ├── Footer.tsx      # 页脚
│   │   ├── DownloadSection.tsx  # 下载按钮
│   │   └── ui/             # shadcn/ui 组件
│   └── lib/
│       ├── utils.ts        # 工具函数
│       └── constants.ts    # 应用常量
├── public/
│   └── voicebox-logo.png   # Logo 资源
└── nixpacks.toml          # Railway 部署配置
```

## 功能特性

- 响应式设计（移动优先）
- 默认深色模式
- SEO 优化元数据
- 支持 Mac、Windows、Linux 的下载链接
- 功能展示
- 平台亮点
- GitHub 集成