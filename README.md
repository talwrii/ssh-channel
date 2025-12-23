# ssh-channel
Send data back through an ssh connection through escape codes.


## Usage
Wrap your ssh session (or your bash session) with `ssh-channel-receive`

```
ssh-channel-receive ssh server
```

In `~/.config/ssh-channel.conf` add a handler command.

Then will ssh is running you can can run:
```
echo hello | ssh-channel-send message
```










