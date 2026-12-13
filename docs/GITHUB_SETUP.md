# Upload Code Arena as a new GitHub repository

Use this guide to publish a fresh copy of Code Arena with its README, screenshots, roadmap, collaboration templates and CI workflows. For changes to an existing repository, go to [Work with branches](#5-work-with-branches).

## Repository details

| Setting | Suggested value |
| --- | --- |
| Owner | `adityabajoria-426` |
| Name | `codearena-platform` |
| Visibility | Choose **Private** to review the project before sharing it publicly |
| Description | A full-stack platform for coding practice, contests and classroom assignments. Students get automated feedback in Python, C++, Java and SQL. Recruiters can run private, timed assessments. |
| Default branch | `main` |
| License | MIT; already included |
| Website | Leave empty until you have a working hosted URL |

Suggested topics:

```text
nextjs typescript react fastapi python postgresql redis celery monaco-editor judge0 coding-platform sql education full-stack docker
```

The commands below use the suggested name. If you choose another name, use the URL GitHub shows for that new repository.

## 1. Extract the project

Extract `codearena.zip` to `C:\Projects`. The project directory should be `C:\Projects\codearena`, containing `README.md`, `apps`, `services`, `docs`, `scripts`, and `.github`.

Use the extracted files as the repository contents. Uploading the ZIP itself would not show the README, source tree or workflows on the repository home page.

Open **Command Prompt** and enter:

```bat
cd /d C:\Projects\codearena
git --version
```

If you extracted somewhere else, change the first command to that exact directory. This package contains no previous `.git` history or configured remote.

## 2. Create an empty repository on GitHub

Open [github.com/new](https://github.com/new), set the details above, and leave **Add a README**, **Add .gitignore**, and **Choose a license** unselected because these files are already in the project. Click **Create repository**.

GitHub's [official import guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) uses this empty-repository approach to avoid conflicting initial commits.

## 3. Commit and push

In Command Prompt, inside `C:\Projects\codearena`:

```bat
git init -b main
git add .
git status --short
git commit -m "Initial release: Code Arena v4.1"
git remote add origin https://github.com/adityabajoria-426/codearena-platform.git
git remote -v
git push -u origin main
```

Use the browser sign-in opened by Git Credential Manager if GitHub asks you to authenticate. Do not put a GitHub token or password in a source file or remote URL.

If Git requests an author identity, configure your name and your own verified GitHub email (or the no-reply address from GitHub email settings), then repeat the commit:

```bat
git config user.name "Aditya Bajoria"
git config user.email "YOUR_VERIFIED_OR_NOREPLY_EMAIL"
```

The `.gitignore` already excludes `.env`, dependency folders, build output, local databases, credentials and backup files. The sample `.env.example` and local demo credentials are intentional documentation. Keep your own provider secrets in `.env`.

## 4. Finish the repository presentation

1. Refresh the repository home page. The README banner, product screenshots, local validation results and navigation should render.
2. Use the **About** gear to add the description and topics above.
3. When the repository is public, open **Settings → General → Social preview → Edit → Upload an image** and choose `docs/images/social-preview.png`. It is 1280 × 640 and below 1 MB. GitHub's [social-preview documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview) explains visibility restrictions.
4. Open **Actions** and inspect the first **Code Arena CI** run. Check the results for the current commit. The evaluation linked from the README records a separate test run.
5. Optionally enable private vulnerability reporting in repository settings. Keep sensitive reports out of public issues.
6. For collaboration, use **Settings → Collaborators → Add people**. The included CODEOWNERS, bug/feature forms and pull-request template are ready to use.

GitHub hosts the source repository. This full-stack app needs a backend, database and workers for a live deployment; GitHub Pages does not run those services. Follow [DEPLOYMENT.md](DEPLOYMENT.md) when choosing hosting.

## 5. Work with branches

```bat
git switch -c feature/your-change
REM Make and check your changes.
git add .
git commit -m "Describe the user-visible change"
git push -u origin feature/your-change
```

Open a pull request to `main`, review the diff and CI, then squash-merge. Use repository rules to require passing checks if that option is available for your visibility and plan. After merging:

```bat
git switch main
git pull --ff-only origin main
```

Keep Windows checkouts outside OneDrive and stop development servers before switching branches if files are locked.

## 6. Optional first release

After CI passes, create a release with tag `v4.1.0`, title **Code Arena v4.1 — Practice. Compete. Grow.**, and notes from [CHANGELOG.md](../CHANGELOG.md). You may attach this source ZIP as a release asset.

The separate **Verify and publish container images** workflow is manual. It first runs CI, then publishes commit-tagged images to your GitHub Container Registry. It does not deploy a server or activate paid services.

## Common upload problems

| Message or symptom | What to do |
| --- | --- |
| `src refspec main does not match any` | Complete `git add .` and the first `git commit` before pushing. |
| `remote origin already exists` | Run `git remote -v`. If it points to a different repository, deliberately update it with `git remote set-url origin YOUR_NEW_REPOSITORY_URL`. |
| `Repository not found` | Check that the new repository exists, the URL is correct, and you are signed in to its owner account. |
| Push rejected because the remote has a README | Do not force-push. Clone that new repository into another folder, copy the extracted project files into it, review, commit and push. |
| README appears one directory below the repository root | Initialize Git in the directory containing `README.md` and `apps`, not in its parent. |
| No images in the README | Commit the `docs/images` and `docs/screenshots` directories along with the README. |
