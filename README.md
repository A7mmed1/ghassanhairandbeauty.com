# Ghassan Hair & Beauty

Edit files under `site/` on a branch. Review the GitHub Actions checks before merging to main. Run `bash ops/test.sh` on Linux with PHP CLI to rehearse locally.

The Linode timer checks main about every three minutes with a read-only key. It validates the site independently of Actions. It publishes only the site directory and substitutes the server-held Maps key for the placeholder. A failed post-switch origin check restores the previous release and pauses deployment. Five successful releases are retained. For a normal rollback revert the unwanted change on main.

The service and script under ops are copies for review. Changing them in Git does not update the installed root-owned files. Only reviewed changes should be installed manually. Domain and mail remain at GoDaddy.

## On the server

- Inspect with `systemctl status ghassan-deploy.timer` and `journalctl -u ghassan-deploy.service -n 30`.
- Check the live origin with `runuser -u ghassan-deploy -- /usr/local/libexec/ghassan-deploy check`.
- Pause with `systemctl stop ghassan-deploy.timer` and confirm the service is idle.
- Inspect `/var/lib/ghassan-deploy/hold` after failure. Verify the current symlink and origin, then fix main with a new commit before removing the hold and starting the timer.
- For an emergency rollback with the timer stopped and service idle, as ghassan-deploy in /var/www/ghassan create a temporary symlink to a known good releases/<commit> directory and atomically rename it over current with mv -Tf. Check the origin before resuming. Never commit credentials or backup archives.

## Verify a rollout

Compare the SHA at the tip of main with the final directory name shown by
`readlink /var/www/ghassan/current`. Allow one polling interval plus the
health check. To trigger the same checks immediately, run
`systemctl start ghassan-deploy.service` on the Linode.
A successful oneshot service returns to inactive between checks. Inspect
`systemctl show ghassan-deploy.service -p Result` for the outcome.
The HTTP check does not submit a contact form or test mailbox delivery.
