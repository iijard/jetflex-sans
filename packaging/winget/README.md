winget does not install fonts directly. Ship the font through Scoop (`packaging/scoop`) or the PowerShell
script in `install/install.ps1`, or publish a winget portable/zip manifest pointing at the release zip
once the repository is public.
