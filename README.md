# HITA 下载中心

[访问下载站](https://hita.haoyanhit.cn/) · [Android 上游](https://github.com/HIT-A/HITA_Android) · [正式发布记录](https://github.com/HIT-A/HITA_Android/releases)

这里维护 HITA Android 正式版的公开索引和下载页。安装包来自上游已发布的正式 Release。此仓库不发布新版本，也不触发应用内更新。

## 数据来源

- `releases.json` 只记录标签、发布时间、原始文件名、字节数和 SHA-256。保留旧版特殊标签和文件名，避免多个名为 app-release.apk 的早期版本互相覆盖。
- 以 GitHub 提供的发布时间为准，页面按北京时间显示。检查文件时比对整个 SHA-256。文件一致性校验不能替代安卓签名验证。
- 源码仓库不收录 APK、调试包、内部候选、私有下载地址或用户数据。仅使用公开稳定版。原始安装包始终可在对应版本的 GitHub 发布页找到。

应用图标来自 [HITA Android](https://github.com/HIT-A/HITA_Android)，许可和署名见 [icon-license.txt](docs/icon-license.txt)。

## 预览与验证

使用 Python 3.10 或更新版本，无需安装 Python 依赖。

```sh
python -B -m unittest discover -s tools -v
python -B tools/build.py
python -B tools/build.py --check
python -m http.server 8080 --bind 127.0.0.1 --directory docs
```

打开 [本机预览](http://127.0.0.1:8080/)。本地预览默认使用 GitHub 原始链接，离线生成列表时不下载 APK。页面模板在 `tools/`，样式、脚本和插画在 `docs/`，生成的 index.html 不纳入版本控制。

## 收录新版本

1. 上游发布正式版后，在本仓库运行 `python -B tools/build.py --sync`。这一步需要 GitHub CLI。脚本仅对上游执行读取操作。
2. 检查 `git diff -- releases.json`。确认标签、包名、文件大小和哈希，并核对首页 Android 最低版本要求。若正式版标签或文件名规则发生变化，请先人工核对。已有资源消失或变更、出现多份 APK、缺失 SHA-256 时，脚本会停止。
3. 执行上面的回归和预览。将清单变更提交至本仓库。合入 main 后由 [发布流程](.github/workflows/publish.yml) 部署。不需要向 Android 仓库写入文件。
4. 发布后验证主页、下载与备用链接，再比对下载文件完整 SHA-256。若上游临时不可达，可在 Actions 中重新运行。没有定时抓取，也不会从测试渠道同步。

## 站内直下

发布时由 `tools/package_site.py` 在干净的 GitHub Actions runner 上创建 `_site/`，仅从清单对应的 GitHub 正式版资源拉取 APK。构建逐个检查长度和完整 SHA-256，全部选中的包通过后才上传并部署。失败时保留上一次已成功的站点。发布不依赖第三方代理或额外密钥。

- 文件路径采用 `/apk/<发布标签>/<原始文件名>`，浏览器下载时建议使用含版本号的文件名。站内直下的请求由同一站点提供，原始文件入口保留在每行 SHA-256 面板中。
- [GitHub Pages 限制](https://docs.github.com/zh/pages/getting-started-with-github-pages/github-pages-limits)为已发布站点 1 GB，每月带宽软限制 100 GB。构建给 APK 预留 980,000,000 字节，按发布时间从新到旧加入，达到预算时其余条目自动改用 GitHub 原始链接。旧版站内路径可能在后续发布时失效，长期引用建议使用发布页链接。
- 自定义域名在 GitHub Pages 设置中管理，工作流部署时不依赖 CNAME 文件。域名指向 GitHub Pages，尚未接入中国大陆下载节点。接入独立镜像时应逐个比对安装包校验值再切换链接，保留 GitHub 作为备用。
