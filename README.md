# NEON NOTES（Windows 桌面便签）

## 不在自己的电脑安装 Python，获取 EXE（推荐）
本项目附带 GitHub Actions 云端 Windows 编译配置。Python 只安装在 GitHub 的临时编译机器上，你自己的 Windows 电脑不需要安装 Python。

1. 登录 GitHub，创建一个新的空仓库（Repository）。
2. 将本 ZIP 解压，把里面的所有文件和 `.github` 文件夹上传到仓库根目录。
   - 确保 `.github/workflows/build-windows.yml` 也一并上传。
3. 打开仓库的 **Actions** 页面，选择 **Build NEON NOTES for Windows**。
4. 如果首次使用 Actions，按页面提示启用工作流；然后点击 **Run workflow**。
5. 等待任务完成，进入本次运行页面底部的 **Artifacts**，下载 `NEON_NOTES-Windows`。
6. 解压下载的文件，双击 `NEON_NOTES.exe` 即可运行。

注意：GitHub 账号需要允许使用 Actions；界面名称可能略有变化。

## 当前版本功能
- 新建、编辑、删除便签
- 自动保存到本机
- 置顶便签
- 多种便签颜色
- 分类和标签
- 标题、正文、标签搜索
- 桌面置顶悬浮便签窗口
- 图片及其他文件附件（复制到应用数据目录）
- 导出 Markdown / TXT
- ZIP 备份便签数据和附件
- 深色科技风界面

## 数据位置
`%APPDATA%\NeonNotes`
请定期使用软件内的“备份全部”保存 ZIP 备份。

## 说明
当前执行环境是 Linux，不能在这里直接产出并验证 Windows EXE；因此通过 GitHub 的 Windows 编译机生成 EXE。云端编译机需要 Python，但你的个人电脑不需要。
