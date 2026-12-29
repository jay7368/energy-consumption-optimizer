# Setup, GitHub and deployment guide

## Install
1. Install Python 3.12, Git, VS Code and PostgreSQL.
2. In psql: `CREATE USER energy_user WITH PASSWORD '...';` and `CREATE DATABASE energy_db OWNER energy_user;`
3. Follow "Run locally" in the README.
4. Data: put `household_power_consumption.txt` in `data/raw`, then run `python -m ml.preprocess`, `python -m ml.train` and `flask --app run import-data --email you@example.com`.
5. Simulator: create a key on the Live page, then `python simulator\sensor_simulator.py` (add `--url` for the live site).

## GitHub
    git switch -c my-change
    git add .
    git status          # .env must not appear
    git commit -m "Describe the change"
    git push -u origin my-change
    git switch main
    git merge my-change
    git push

## Render and Neon
1. Create a Neon database and copy the direct (unpooled) connection string.
2. On Render choose New, Blueprint, select the repository and enter `DATABASE_URL`.
3. `render.yaml` sets the build (install and migrate), start command, health check and variables.
4. Pushes to `main` redeploy automatically. Read errors in the service's Logs tab.

## Backups and free limits
    pg_dump "YOUR_NEON_STRING" -Fc -f ..\energy-backup.dump
Keep backups outside the repository. The free web service sleeps when idle. Check Render and Neon for current usage limits.

## If a secret is exposed
- Database: reset the password in Neon, then update `DATABASE_URL` on Render.
- `SECRET_KEY`: replace it on Render (users must log in again).
- Device key: delete that row from `sensor_devices` and create a new key.
Removing a file from Git does not remove it from history, so always change the secret.

## Troubleshooting
- Build fails at `db upgrade`: check `DATABASE_URL`.
- 500 error: read the Render logs.
- Live chart is silent: check the device key and the simulator's `--url`.
