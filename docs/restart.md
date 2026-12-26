# Restarting Domoticz

Domoticz loads plugin code only at startup, so an installed, updated, or
reverted plugin becomes active after a restart. PyPluginStore can request that
restart for you, through the **Restart Domoticz** button in the store header and
for the one-time [shared dependencies](shared_dependencies.md) setup. This page
describes what the restart needs on each platform.

## Restart button

The **Restart Domoticz** button asks the host OS to restart Domoticz. This is not handled by a Domoticz JSON API endpoint.

After the request is accepted, the page disables its controls and waits for
Domoticz to come back with the installed PyPluginStore version. If Domoticz does
not recover within two minutes, controls are restored and the page shows manual
recovery guidance inline.

The built-in Linux restart supports a host service named `domoticz.service`.
In a container, the button works only when **Container Restart** is enabled and
the container has a restart policy. See [Containers](#containers).

Restart diagnostics for all platforms are written to `restart_domoticz.log` in
the PyPluginStore folder. Command output that is not valid text, such as
localized Windows console output, is logged with `�` replacement characters.
Those characters are cosmetic and do not mean the command failed.

## Linux restart authorization

On Linux PyPluginStore tries these non-interactive service commands, in order:

1. `systemctl restart domoticz.service`
2. `sudo -n systemctl restart domoticz.service`
3. `service domoticz restart`
4. `sudo -n service domoticz restart`

For the button to work, the user running Domoticz must have permission to restart the service. On Linux, use either a tightly scoped polkit rule or a tightly scoped sudoers rule. Do not grant broad passwordless sudo such as `NOPASSWD: ALL`, and do not allow arbitrary `systemctl` commands.

### Polkit authorization (recommended)

On systemd hosts, polkit can authorize the direct `systemctl restart domoticz.service` attempt without using `sudo`. This matches the first Linux command PyPluginStore tries.

Create `/etc/polkit-1/rules.d/49-pypluginstore-domoticz-restart.rules` as root:

```javascript
polkit.addRule(function(action, subject) {
    if (action.id == "org.freedesktop.systemd1.manage-units" &&
        subject.user == "domoticz" &&
        action.lookup("unit") == "domoticz.service" &&
        action.lookup("verb") == "restart") {
        return polkit.Result.YES;
    }
});
```

Keep the rule owned by root and not writable by the Domoticz user:

```bash
sudo chown root:root /etc/polkit-1/rules.d/49-pypluginstore-domoticz-restart.rules
sudo chmod 0644 /etc/polkit-1/rules.d/49-pypluginstore-domoticz-restart.rules
```

### Sudoers configuration

If you prefer to use `sudo` or if the host does not support polkit, first find the OS user that runs Domoticz and the absolute command path that sudoers must match:

```bash
systemctl show -p User --value domoticz.service
ps -o user= -C domoticz
command -v systemctl
```

Then create a dedicated sudoers file with `visudo`:

```bash
sudo visudo -f /etc/sudoers.d/pypluginstore-domoticz-restart
```

Add one line, replacing `domoticz` with the Domoticz OS user and `/usr/bin/systemctl` with the `command -v systemctl` output:

```sudoers
domoticz ALL=(root) NOPASSWD: /usr/bin/systemctl restart domoticz.service
```

This matches the second Linux command PyPluginStore tries: `sudo -n systemctl restart domoticz.service`. The command must stay limited to `restart domoticz.service`; broader rules would let the Domoticz process control unrelated system services.

Validate the sudoers syntax and check the permission without prompting:

```bash
sudo visudo -c -f /etc/sudoers.d/pypluginstore-domoticz-restart
sudo chown root:root /etc/sudoers.d/pypluginstore-domoticz-restart
sudo chmod 0440 /etc/sudoers.d/pypluginstore-domoticz-restart
sudo -u domoticz sudo -n -l /usr/bin/systemctl restart domoticz.service
```

If the host does not use systemd, add the same kind of narrow rule for the exact service command path returned by `command -v service`:

```sudoers
domoticz ALL=(root) NOPASSWD: /usr/sbin/service domoticz restart
```

## Windows restart authorization and diagnostics

On Windows, PyPluginStore creates a one-shot Task Scheduler task at the highest
privilege level and runs it as `SYSTEM`. The Domoticz service account must be
allowed to create and start that task. The task then tries PowerShell
`Restart-Service -Name Domoticz` and `sc stop/start Domoticz`. If task creation,
launch, or service restart is not permitted, Domoticz keeps running.

PyPluginStore writes `restart_domoticz.ps1` and `restart_domoticz.cmd` beside the
manager and schedules `\PyPluginStore-Domoticz-Restart`. If task creation or
launch fails, `restart_domoticz.log` contains the `schtasks.exe` output. If the
task starts but no helper output appears, check its Task Scheduler history. Use
any recorded `Restart-Service` or `sc.exe` output to correct the service name,
permissions, or Windows service configuration.

## Containers

Domoticz has no restart command, and the Docker image runs no service manager.
Inside a container, PyPluginStore can only restart Domoticz by stopping it and
relying on the container restart policy to start it again. Domoticz exits
normally when stopped, so use `unless-stopped` or `always`: with `on-failure` or
no policy, the container stays down. Give the container a restart policy first:

```yaml
services:
  domoticz:
    image: domoticz/domoticz:stable
    restart: unless-stopped
```

or with `docker run`, add `--restart unless-stopped`. Then set **Container
Restart** to **Enabled** on the PyPluginStore hardware page.

The [shared dependencies](shared_dependencies.md) `.pth` file lives in
`/opt/venv`, which is part of the image, so it is lost when the container is
recreated (for example after an image upgrade). With **Container Restart**
enabled, PyPluginStore writes the file again and restarts Domoticz once on the
first start of the new container. With it disabled, the header asks you to
restart Domoticz yourself.

PyPluginStore treats Docker, Podman and Kubernetes as containers. In Kubernetes,
the default pod `restartPolicy: Always` brings Domoticz back.
