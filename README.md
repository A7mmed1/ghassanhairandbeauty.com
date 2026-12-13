# Ghassan Hair & Beauty

[Live website](https://ghassanhairandbeauty.com/) · [Pricing](https://ghassanhairandbeauty.com/pricing.html) · [Gallery](https://ghassanhairandbeauty.com/gallery.html) · [Deployment checks](../../actions/workflows/site.yml)

This repository powers a Calgary hair salon’s production website. Visitors can compare services and prices, browse photos and contact the salon. The website runs on a single Linode. GoDaddy handles domain registration and email.

## System design

The web server serves the active release from a single directory. A separate deployment service pulls changes from GitHub. This lets the server validate each release without giving a GitHub Actions runner shell access to production.

```mermaid
flowchart TD
    PR[Proposed change] --> CI[GitHub Actions]
    PR -->|Merge| Main[Main branch]
    Main --> CI
    Main -->|Read-only pull| Stage[Stage site files on Linode]
    Stage --> Validate[Check files and PHP, insert Maps key]
    Validate --> Switch[Switch current symlink]
    Switch --> Check{Six HTTPS checks pass?}
    Check -->|Yes| Keep[Keep release and prune older copies]
    Check -->|No| Undo[Restore previous release and pause]
```

**Two independent checks.** GitHub Actions runs [the test script](ops/test.sh) on pull requests and pushes to main. The Linode timer polls main about every three minutes. It runs its own checks and does not wait for Actions, so review the pull request checks before merging.

**Contact form.** [The browser script](site/js/contact.js) submits the form to [contact.php](site/contact.php), which calls PHP’s mail function. The release checks verify the contact page without sending a message. They cannot confirm mailbox delivery.

## Local development

Use PHP CLI and Bash on Linux. From the repository root, run

```sh
bash ops/test.sh
php -S 127.0.0.1:8080 -t site
```

Open [the local site](http://127.0.0.1:8080/). The test script checks required files, lints PHP, checks for unexpected key material and rehearses switching and restoring a release in a temporary directory. The map uses a placeholder locally. Avoid submitting the real contact form during preview.

## Making changes

| Task | File |
| --- | --- |
| Edit the landing page | [index.php](site/index.php) |
| Update services or prices | [services.html](site/services.html) and [pricing.html](site/pricing.html) |
| Update photos | [gallery.html](site/gallery.html) and [images](site/img/) |
| Change contact details | [contact.html](site/contact.html) |
| Review the deployment logic | [deploy.py](ops/deploy.py) and [timer](ops/ghassan-deploy.timer) |

Only `site/` is published. Keep the Maps placeholder in the contact page and credentials out of Git. The server inserts the browser key during staging. Changes to the scripts and systemd units in `ops/` require a separate manual installation after review.

## Rollback

The service retains the active release and up to four previous releases. Revert an unwanted change on main for a normal rollback. A failed post-switch check restores the previous release and leaves a hold for investigation.

<details>
<summary>Operator runbook</summary>

### On the server

- Inspect with `systemctl status ghassan-deploy.timer` and `journalctl -u ghassan-deploy.service -n 30`.
- Check the live origin with `runuser -u ghassan-deploy -- /usr/local/libexec/ghassan-deploy check`.
- Pause with `systemctl stop ghassan-deploy.timer` and confirm the service is idle.
- Inspect `/var/lib/ghassan-deploy/hold` after failure. Verify the current symlink and origin, then fix main with a new commit before removing the hold and starting the timer.
- For an emergency rollback with the timer stopped and service idle, as ghassan-deploy in /var/www/ghassan create a temporary symlink to a known good releases/<commit> directory and atomically rename it over current with mv -Tf. Check the origin before resuming. Never commit credentials or backup archives.

### Verify a rollout

Compare the SHA at the tip of main with the final directory name shown by
`readlink /var/www/ghassan/current`. Allow one polling interval plus the
health check. To trigger the same checks immediately, run
`systemctl start ghassan-deploy.service` on the Linode.
A successful oneshot service returns to inactive between checks. Inspect
`systemctl show ghassan-deploy.service -p Result` for the outcome.
The HTTP check does not submit a contact form or test mailbox delivery.

</details>
