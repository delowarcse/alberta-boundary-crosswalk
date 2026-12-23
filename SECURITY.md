# Security policy

## Supported versions

Security fixes are made for the latest released version.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private vulnerability reporting instead: on the repository page, open the **Security** tab and choose **Report a vulnerability**. You should receive a reply within seven days.

Problems that matter most here:

- script or HTML injection through unit names into the maps or the app;
- SQL injection through configuration values into the PostGIS path;
- path traversal through a config file;
- the app reachable beyond the computer without the user asking for it;
- any network call other than `crosswalk fetch` and map tiles loaded by the browser.

## Data

This project uses only public boundaries and published aggregate counts. If you find anything that looks like personal or confidential information, report it privately as above so it can be removed from the history.
