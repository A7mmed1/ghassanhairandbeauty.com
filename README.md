# Ghassan Hair & Beauty

The website lives in `site/`. The initial import came from the production Linode. The domain and email stay with GoDaddy.

Run `bash ops/test.sh` on Linux with PHP CLI before merging. GitHub Actions checks pull requests and pushes to main. Its switch and rollback rehearsal uses a disposable directory. It has no access to production.

Only deploy the contents of `site/`. Replace the single Maps placeholder in the release copy of contact.html with the server-held browser key before activation. Keep the key out of Git and logs. Keep PHP-FPM for contact.php and verify mail delivery separately.

Do not publish the repository root, hidden files, archives or credentials. A successful CI run alone does not change the live site.
