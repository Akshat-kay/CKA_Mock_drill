# Private GitHub handoff

Extract the source archive and open its `kubedrill` directory. Review the source, run tests, and verify naming collisions before choosing a public repository name. Create a **private**, empty GitHub repository manually. Do not add a second README or license on GitHub; both are provided here.

```sh
git init -b main
git add .
git diff --cached --stat
git commit -m "Initial KubeDrill local-first CKA practice preview"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_PRIVATE_REPO.git
git push -u origin main
```

Configure your own Git identity first. Run GitHub Actions and the manual live smoke workflow. Review actual results and known limitations before switching visibility or tagging a release. Do not include test state, kubeconfigs, credentials or employer details. `v0.1.0` is a preview, not a full exam platform. The repository was generated with AI assistance; review and understand the implementation before claiming individual contributions in a portfolio.
