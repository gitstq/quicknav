# 🚀 QuickNav

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![GitHub stars](https://img.shields.io/github/stars/gitstq/quicknav.svg)](https://github.com/gitstq/quicknav/stargazers)

**[简体中文](#简体中文) | [繁體中文](#繁體中文) | English**

---

## 🎉 Project Introduction

QuickNav is a **smart directory navigation tool** that helps developers jump between frequently used directories instantly. Inspired by [zoxide](https://github.com/ajeetdsouza/zoxide), but with enhanced features including **tag management**, **fuzzy search**, and **usage statistics**.

### Why QuickNav?

- ⚡ **Lightning Fast** - Jump to any directory in milliseconds with fuzzy matching
- 🏷️ **Tag System** - Organize directories with custom tags for quick filtering
- 🔍 **Smart Search** - Multiple matching strategies: alias, tag, path, and fuzzy
- 📊 **Usage Statistics** - Track your most visited directories
- 🔄 **Auto Detection** - Automatically detect project types (Python, Node, Rust, etc.)
- 💾 **Import/Export** - Sync your configuration across machines
- 🐚 **Shell Integration** - Seamless integration with bash/zsh

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🏷️ **Tag Management** | Add custom tags to directories for easy categorization |
| 🔍 **Fuzzy Search** | Find directories even with typos using rapidfuzz |
| 📊 **Usage Tracking** | See your most visited and recent directories |
| 🔄 **Project Detection** | Auto-detect Python, Node, Rust, Go, and more |
| 📤 **Config Sync** | Export/import settings between machines |
| 🧹 **Auto Cleanup** | Remove directories that no longer exist |

---

## 🚀 Quick Start

### Installation

```bash
# Using pip
pip install quicknav

# Or install from source
git clone https://github.com/gitstq/quicknav.git
cd quicknav
pip install -e .
```

### Basic Usage

```bash
# Add a directory
qn add /path/to/project --alias proj --tags work,python

# Jump to directory
qn go proj

# Search directories
qn search python

# List all tracked directories
qn list

# Show statistics
qn stats
```

### Shell Integration

Add this to your `~/.bashrc` or `~/.zshrc`:

```bash
# QuickNav shell integration
qn_cd() {
    local dir
    dir=$(qn go "$1" --print 2>/dev/null)
    if [[ -n "$dir" && -d "$dir" ]]; then
        cd "$dir"
    else
        echo "Directory not found: $1" >&2
        return 1
    fi
}

alias q='qn_cd'
```

Then reload your shell:

```bash
source ~/.bashrc  # or ~/.zshrc
```

Now you can use:

```bash
q proj    # Jump to 'proj' directory
```

---

## 📖 Detailed Usage Guide

### Adding Directories

```bash
# Add current directory
qn add .

# Add with alias and tags
qn add /home/user/projects/myapp --alias myapp --tags work,python,web

# Add with description
qn add ~/Documents --description "Personal documents"
```

### Navigation

```bash
# Jump by alias
qn go myapp

# Jump by tag
qn go --tag work

# Fuzzy search
qn go myap -f

# Print path (for scripting)
qn go myapp --print
```

### Searching

```bash
# Search by name/alias
qn search python

# Search by tag
qn search --tag work

# Search by project type
qn search --type node

# Fuzzy search
qn search pythn -f
```

### Managing Tags

```bash
# Create a tag
qn tag work --color blue

# List all tags
qn tags

# Remove a tag
qn rmtag work
```

### Editing Directories

```bash
# Update alias
qn edit /path/to/dir --alias newname

# Add tags
qn edit myapp --add-tags important,backend

# Remove tags
qn edit myapp --remove-tags old

# Set description
qn edit myapp --description "Main backend service"
```

### Statistics

```bash
# Show usage statistics
qn stats
```

Output:
```
╭─────────────────────╮
│ QuickNav Statistics │
╰─────────────────────╯

Overview
  Total directories: 25
  Total tags: 8
  Total visits: 142

Most Visited
  projects/myapp (45 visits)
  work/backend (32 visits)
  ...

Project Types
  python: 12
  node: 8
  rust: 3
```

### Import/Export

```bash
# Export configuration
qn export quicknav_backup.json

# Import configuration
qn import quicknav_backup.json

# Import and replace existing
qn import quicknav_backup.json --replace
```

### Cleanup

```bash
# Remove directories that no longer exist
qn cleanup

# Force cleanup without confirmation
qn cleanup -f
```

---

## 💡 Design Philosophy

### Why Another Directory Jumper?

While tools like `zoxide` and `autojump` are excellent, QuickNav adds:

1. **Tag-based organization** - Group directories by context (work, personal, client)
2. **Rich metadata** - Store descriptions, project types, and custom attributes
3. **Flexible search** - Multiple matching strategies with weighted scoring
4. **Python ecosystem** - Easy to extend and customize

### Architecture

```
quicknav/
├── cli.py          # Command-line interface (Click)
├── database.py     # JSON-based storage
├── models.py       # Data models (dataclasses)
└── search.py       # Fuzzy search engine (rapidfuzz)
```

### Future Plans

- [ ] fzf integration for interactive selection
- [ ] Shell tab completion
- [ ] Cloud sync support
- [ ] Plugin system for custom matchers

---

## 📦 Requirements

- Python 3.8+
- Dependencies:
  - `click` - CLI framework
  - `rich` - Beautiful terminal output
  - `rapidfuzz` - Fast fuzzy matching
  - `toml` - Configuration parsing

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Inspired by [zoxide](https://github.com/ajeetdsouza/zoxide)
- Fuzzy matching powered by [rapidfuzz](https://github.com/rapidfuzz/RapidFuzz)
- Beautiful CLI output with [rich](https://github.com/Textualize/rich)
- CLI framework by [click](https://github.com/pallets/click)

---

**Made with ❤️ by [gitstq](https://github.com/gitstq)**

---

<a name="简体中文"></a>
## 🇨🇳 简体中文

### 🎉 项目介绍

QuickNav 是一款**智能目录导航工具**，帮助开发者在常用目录间快速跳转。受 [zoxide](https://github.com/ajeetdsouza/zoxide) 启发，但增加了**标签管理**、**模糊搜索**和**使用统计**等增强功能。

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🏷️ **标签管理** | 为目录添加自定义标签，便于分类 |
| 🔍 **模糊搜索** | 即使输入有误也能找到目标目录 |
| 📊 **使用统计** | 追踪最常访问和最近访问的目录 |
| 🔄 **项目检测** | 自动识别 Python、Node、Rust、Go 等项目类型 |
| 📤 **配置同步** | 在多台机器间导入/导出设置 |

### 🚀 快速开始

```bash
# 安装
pip install quicknav

# 添加目录
qn add /path/to/project --alias proj --tags work,python

# 跳转目录
qn go proj

# 搜索目录
qn search python

# 查看统计
qn stats
```

### 📖 详细使用

```bash
# 添加当前目录
qn add .

# 使用别名跳转
qn go proj

# 按标签搜索
qn search --tag work

# 创建标签
qn tag work --color blue

# 导出配置
qn export backup.json

# 清理不存在的目录
qn cleanup
```

### 🐚 Shell 集成

添加到 `~/.bashrc` 或 `~/.zshrc`：

```bash
qn_cd() {
    local dir
    dir=$(qn go "$1" --print 2>/dev/null)
    if [[ -n "$dir" && -d "$dir" ]]; then
        cd "$dir"
    fi
}
alias q='qn_cd'
```

---

<a name="繁體中文"></a>
## 🇹🇼 繁體中文

### 🎉 專案介紹

QuickNav 是一款**智慧目錄導航工具**，幫助開發者在常用目錄間快速跳轉。受 [zoxide](https://github.com/ajeetdsouza/zoxide) 啟發，但增加了**標籤管理**、**模糊搜尋**和**使用統計**等增強功能。

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🏷️ **標籤管理** | 為目錄添加自訂標籤，便於分類 |
| 🔍 **模糊搜尋** | 即使輸入有誤也能找到目標目錄 |
| 📊 **使用統計** | 追蹤最常存取和最近存取的目錄 |
| 🔄 **專案偵測** | 自動識別 Python、Node、Rust、Go 等專案類型 |
| 📤 **設定同步** | 在多台機器間匯入/匯出設定 |

### 🚀 快速開始

```bash
# 安裝
pip install quicknav

# 添加目錄
qn add /path/to/project --alias proj --tags work,python

# 跳轉目錄
qn go proj

# 搜尋目錄
qn search python

# 查看統計
qn stats
```

### 📖 詳細使用

```bash
# 添加當前目錄
qn add .

# 使用別名跳轉
qn go proj

# 按標籤搜尋
qn search --tag work

# 建立標籤
qn tag work --color blue

# 匯出設定
qn export backup.json

# 清理不存在的目錄
qn cleanup
```

### 🐚 Shell 整合

添加到 `~/.bashrc` 或 `~/.zshrc`：

```bash
qn_cd() {
    local dir
    dir=$(qn go "$1" --print 2>/dev/null)
    if [[ -n "$dir" && -d "$dir" ]]; then
        cd "$dir"
    fi
}
alias q='qn_cd'
```
