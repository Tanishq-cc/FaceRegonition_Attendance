# GitHub Upload Guide

This guide is for the customized Face Attendance project in this workspace.

## Repository

- GitHub: https://github.com/Tanishq-cc/FaceRegonition_Attendance
- Branch: `main`
- Remote: `origin`
- The current checkout is already initialized and connected to GitHub.

## Open the project in VS Code

1. Open the project folder in VS Code.
2. Select **Terminal > New Terminal**.
3. Confirm the terminal is at the project root:

   ```bash
   git rev-parse --show-toplevel
   ```

Do not run `git init` again in this existing checkout. It does not connect the
folder to GitHub. Likewise, do not run `git remote add origin` when `origin`
already exists.

## Check repository status

Run:

```bash
git status
git remote -v
git branch --show-current
```

The `origin` URL should be:

```text
https://github.com/Tanishq-cc/FaceRegonition_Attendance.git
```

The current branch should be `main`. If the `origin` URL needs correcting, use
`set-url` rather than `remote add`:

```bash
git remote set-url origin https://github.com/Tanishq-cc/FaceRegonition_Attendance.git
```

## Save and push new changes

After editing files, review and commit only the changes you intend to publish:

```bash
git status
git diff
git add path/to/changed-file
git diff --cached --check
git diff --cached
git commit -m "Describe your change"
git push
```

Replace `path/to/changed-file` and the commit message with your actual changes.
Use `git add .` only after reviewing `git status` and confirming there are no
local secrets or unrelated files to stage.

If Git reports `nothing to commit, working tree clean`, there are no saved
changes to commit. If `git push` reports `Everything up-to-date`, GitHub already
has all local commits; both messages are normal and are not errors.

For the first push from a newly cloned branch only, set its upstream with:

```bash
git push -u origin main
```

Later pushes from `main` can use `git push`.

## Get a fresh copy

To download the project into a new folder, clone it instead of initializing a
blank repository:

```bash
git clone https://github.com/Tanishq-cc/FaceRegonition_Attendance.git
cd FaceRegonition_Attendance
```

## Keep configuration private

- Keep local `.env` files, passwords, SMTP credentials, and database secrets out
  of Git.
- Use the `.env.example` files as templates; replace their placeholder values
  only in local `.env` files.
- The backend needs valid SMTP settings in `backend/.env` to send signup email
  verification codes. Never paste an email app password into a commit or chat.
- Check that the local backend environment file is ignored:

  ```bash
  git check-ignore backend/.env
  ```

## Project features

- Django backend with a React frontend and MongoDB Atlas configuration.
- Student signup requires a face photo and email verification.
- Admin signup uses email verification and creates staff accounts, not
  superusers. Any person who can verify an email can create a staff account.
- Verification email delivery requires valid SMTP credentials configured
  locally.
