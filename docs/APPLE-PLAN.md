# Apple-Programme und Systemwerkzeuge: Bestand und Arbeitsplan

Erzeugt mit `scripts/apple_inventory.py` auf macOS 15.7.4 (24G517). Je Funktion 5 von 5 native Läufe mit Gegenprobe, sonst keine Karte.

## Arbeitsplan

| Welle | Inhalt | Wer |
|---|---|---|
| 0 (fertig) | Finder, Notizen, `textutil` | Atlas |
| 1 | Systemwerkzeuge Bild, Audio, Dokument | Agent A |
| 1 | Systemwerkzeuge Dateien und Daten | Agent B |
| 1 | System Events (eigene Testdateien), Safari (eigene Testseite) | Agent C |
| 2 | Apps mit Skriptwörterbuch nach Freigabe „Automation“ durch den Nutzer | offen |
| 3 | Apps ohne Skriptwörterbuch: Bedienungshilfen, Menüs, Tastatur; Runner fehlen | offen |

## Apps

| App | Version | Skriptwörterbuch (Klassen/Befehle) | Stand |
|---|---|---|---|
| Activity Monitor | 10.14 | – | Welle 3: braucht Oberflächen-Runner |
| AirPort Utility | 6.3.9 | – | Welle 3: braucht Oberflächen-Runner |
| App Store | 3.0 | – | Welle 3: braucht Oberflächen-Runner |
| Apple Diagnostics | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Archive Utility | 10.15 | – | Welle 3: braucht Oberflächen-Runner |
| Audio MIDI Setup | 3.6 | – | Welle 3: braucht Oberflächen-Runner |
| Automator | 2.10 | – | Welle 3: braucht Oberflächen-Runner |
| AVB Configuration | 1320.3 | – | Welle 3: braucht Oberflächen-Runner |
| Batteries | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Bluetooth File Exchange | 9.0 | 0/2 | Welle 2: wartet auf Freigabe (not_running) |
| BluetoothSetupAssistant | 9.0 | – | Welle 3: braucht Oberflächen-Runner |
| Books | 7.6 | – | Welle 3: braucht Oberflächen-Runner |
| Boot Camp Assistant | 6.1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Calculator | 11.0 | – | Welle 3: braucht Oberflächen-Runner |
| Calendar | 15.0 | 10/16 | Welle 2: wartet auf Freigabe (consent_required) |
| Certificate Assistant | 5.0 | – | Welle 3: braucht Oberflächen-Runner |
| Chess | 3.18 | – | Welle 3: braucht Oberflächen-Runner |
| Clock | 1.1 | – | Welle 3: braucht Oberflächen-Runner |
| ColorSync Utility | 12.1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Console | 1.1 | 0/1 | Welle 2: wartet auf Freigabe (not_running) |
| Contacts | 14.0 | 18/8 | Welle 2: wartet auf Freigabe (consent_required) |
| Desk View | 2.0 | – | Welle 3: braucht Oberflächen-Runner |
| Dictionary | 2.3.0 | – | Welle 3: braucht Oberflächen-Runner |
| Digital Color Meter | 5.26 | – | Welle 3: braucht Oberflächen-Runner |
| Directory Utility | 6.4 | – | Welle 3: braucht Oberflächen-Runner |
| Disk Utility | 22.7 | – | Welle 3: braucht Oberflächen-Runner |
| DVD Player | 6.0 | – | Welle 3: braucht Oberflächen-Runner |
| Enhanced Logging | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Erase Assistant | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Expansion Slot Utility | 2.0 | – | Welle 3: braucht Oberflächen-Runner |
| FaceTime | 36 | – | ausgeschlossen: Anrufe an echte Personen |
| Feedback Assistant | 5.1 | – | Welle 3: braucht Oberflächen-Runner |
| Finder | 15.5 | 32/24 | fertig: 33 Aktionen |
| FindMy | 4.0 | – | Welle 3: braucht Oberflächen-Runner |
| Folder Actions Setup | 1.2 | 0/1 | Welle 2: wartet auf Freigabe (not_running) |
| Font Book | 11.0 | – | Welle 3: braucht Oberflächen-Runner |
| Freeform | 3.5 | – | Welle 3: braucht Oberflächen-Runner |
| GarageBand | 10.4.13 | – | Welle 3: braucht Oberflächen-Runner |
| Grapher | 2.7 | – | Welle 3: braucht Oberflächen-Runner |
| Home | 9.0 | – | Welle 3: braucht Oberflächen-Runner |
| Image Capture | 8.0 | – | Welle 3: braucht Oberflächen-Runner |
| Image Events | 1.1.6 | 17/13 | Welle 2: wartet auf Freigabe (consent_required) |
| Image Playground | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| iMovie | 10.4.4 | – | Welle 3: braucht Oberflächen-Runner |
| Installer | 6.2.0 | – | Welle 3: braucht Oberflächen-Runner |
| iPhone Mirroring | 1.3 | – | Welle 3: braucht Oberflächen-Runner |
| iPhoto | 9.6.1 | – | Welle 3: braucht Oberflächen-Runner |
| Keychain Access | 11.0 | – | Welle 3: braucht Oberflächen-Runner |
| Language Chooser | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Logic Pro | 12.2 | – | Welle 3: braucht Oberflächen-Runner |
| Mail | 16.0 | 30/23 | ausgeschlossen: Versand und echte Postfächer; nur mit eigenem Testkonto |
| Maps | 3.0 | – | Welle 3: braucht Oberflächen-Runner |
| MediaMLPluginApp | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Messages | 14.0 | 7/14 | ausgeschlossen: Versand an echte Personen |
| Migration Assistant | 15.7 | – | Welle 3: braucht Oberflächen-Runner |
| Music | 1.5.6 | 26/31 | Welle 2: wartet auf Freigabe (consent_required) |
| MusicRecognitionMac | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| News | 10.5 | – | Welle 3: braucht Oberflächen-Runner |
| Notes | 4.12.7 | 5/2 | fertig: 20 Aktionen |
| Paired Devices | 6.8.0 | – | Welle 3: braucht Oberflächen-Runner |
| Passwords | 1.6 | – | ausgeschlossen: Zugangsdaten |
| PeopleMessageService | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Photo Booth | 13.1 | – | Welle 3: braucht Oberflächen-Runner |
| Photos | 10.0 | 6/18 | Welle 2: wartet auf Freigabe (consent_required) |
| Podcasts | 1.1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Preview | 11.0 | – | Welle 3: braucht Oberflächen-Runner |
| Print Center | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Pro Display Calibrator | None | – | Welle 3: braucht Oberflächen-Runner |
| QuickTime Player | 10.5 | 8/25 | Welle 2: wartet auf Freigabe (consent_required) |
| rcd | 362 | – | Welle 3: braucht Oberflächen-Runner |
| Reminders | 7.0 | 4/1 | Welle 2: wartet auf Freigabe (consent_required) |
| Remote Desktop | 3.10 | – | Welle 3: braucht Oberflächen-Runner |
| Rosetta 2 Updater | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Safari | 26.3 | 6/16 | Welle 1, Agent C |
| Screen Sharing | 5.3 | 0/1 | Welle 2: wartet auf Freigabe (not_running) |
| Screen Time | 3.0 | – | Welle 3: braucht Oberflächen-Runner |
| Script Editor | 2.11 | – | ausgeschlossen: führt beliebigen Code aus |
| Setup Assistant | 10.10 | – | Welle 3: braucht Oberflächen-Runner |
| Shortcuts | 7.0 | 5/12 | Welle 2: wartet auf Freigabe (not_running) |
| Shortcuts Events | 1.0 | 5/12 | Welle 2: wartet auf Freigabe (consent_required) |
| ShortcutsActions | None | – | Welle 3: braucht Oberflächen-Runner |
| Stickies | 10.3 | – | Welle 3: braucht Oberflächen-Runner |
| Stocks | 7.4 | – | Welle 3: braucht Oberflächen-Runner |
| Swift Playground | 4.7 | – | Welle 3: braucht Oberflächen-Runner |
| System Events | 1.3.6 | 93/27 | Welle 1, Agent C |
| System Settings | 15.0 | 5/13 | Welle 2: wartet auf Freigabe (consent_required) |
| Terminal | 2.14 | 4/12 | ausgeschlossen: jeder Befehl führt Code aus |
| TestFlight | 3.8.0 | – | Welle 3: braucht Oberflächen-Runner |
| TextEdit | 1.20 | – | Welle 3: braucht Oberflächen-Runner |
| Ticket Viewer | 4.1 | – | Welle 3: braucht Oberflächen-Runner |
| Tips | 15.7 | – | Welle 3: braucht Oberflächen-Runner |
| TV | 1.5.6 | 16/29 | Welle 2: wartet auf Freigabe (consent_required) |
| UserNotificationCenter | 82 | – | Welle 3: braucht Oberflächen-Runner |
| VoiceMemos | 3.1 | – | Welle 3: braucht Oberflächen-Runner |
| VoiceOver | 10 | 8/14 | Welle 2: wartet auf Freigabe (not_running) |
| VoiceOver Utility | 10 | – | Welle 3: braucht Oberflächen-Runner |
| Weather | 5.1 | – | Welle 3: braucht Oberflächen-Runner |
| WidgetKit Simulator | 1.0 | – | Welle 3: braucht Oberflächen-Runner |
| Wireless Diagnostics | 11.0 | – | Welle 3: braucht Oberflächen-Runner |
| Xcode | 16.0 | 21/16 | Welle 2: wartet auf Freigabe (not_running) |

Hintergrunddienste ohne eigene Bedienfunktion (91), nicht eingeplant: AOSUIPrefPaneLauncher, About This Mac, AddPrinter, AddressBookUrlForwarder, AirPlayUIAgent, AirPort Base Station Agent, AppleScript Utility, AskToMessagesHost, Automator Application Stub, Automator Installer, BluetoothUIServer, BluetoothUIService, CalendarFileHandler, Captive Network Assistant, ControlCenter, ControlStrip, CoreLocationAgent, CoreServicesUIAgent, Coverage Details, Database Events, Diagnostics Reporter, DiscHelper, DiskImageMounter, Dock, Dwell Control, EscrowSecurityAlert, Family, FileProvider-Feedback, FolderActionsDispatcher, Game Center, IOUIAgent, Install Command Line Developer Tools, Install in Progress, Installer Progress, JavaLauncher, KeyboardAccessAgent, KeyboardSetupAssistant, Keychain Circle Notification, Launchpad, MTLReplayer, ManagedClient, Memory Slot Utility, Mission Control, NetAuthAgent, NotificationCenter, NowPlayingTouchUI, OBEXAgent, ODSAgent, OSDUIHelper, PIPAgent, Pass Viewer, PeopleViewService, PowerChime, PreviewShell, Problem Reporter, ProfileHelper, RapportUIAgent, RegisterPluginIMApp, ScreenSaverEngine, Screenshot, Script Menu, ScriptMonitor, ShortcutDroplet, Siri, Siri, Software Update, SpacesTouchBarAgent, Spotlight, StageManagerOnboarding, System Information, SystemUIServer, TextInputMenuAgent, TextInputSwitcher, ThermalTrap, Time Machine, TipsSpotlightHandler, UIKitSystem, UniversalAccessControl, UniversalControl, UnmountAssistantAgent, WallpaperAgent, WatchFaceAlert, WiFiAgent, WindowManager, WindowManagerShowDesktopEducation, WorkoutAlert-Mac, iCloud, iCloud+, iOS App Installer, loginwindow, screencaptureui.

## Systemwerkzeuge

**Welle 1, A · Bild, Audio, Dokument:** `sips`, `tiffutil`, `iconutil`, `afconvert`, `afinfo`, `say`, `textutil`

**Welle 1, B · Dateien und Daten:** `plutil`, `ditto`, `zip`, `unzip`, `tar`, `gzip`, `bzip2`, `shasum`, `md5`, `base64`, `file`, `stat`, `xattr`, `iconv`, `uuidgen`, `cp`, `mv`, `mkdir`, `split`

**Ausgeschlossen, Code ausführen:** `sh`, `bash`, `zsh`, `csh`, `tcsh`, `ksh`, `dash`, `python3`, `perl`, `ruby`, `osascript`, `osacompile`, `awk`, `env`, `xargs`, `find`, `make`, `swift`, `git`, `ssh`, `scp`, `sftp`, `nc`, `curl`, `launchctl`, `at`, `crontab`

**Ausgeschlossen, Rechte, Konten, Schlüssel:** `sudo`, `su`, `login`, `passwd`, `security`, `codesign`, `spctl`, `tccutil`, `dscl`, `sysadminctl`, `profiles`, `defaults`

**Ausgeschlossen, Datenträger und System:** `diskutil`, `hdiutil`, `newfs_hfs`, `newfs_apfs`, `mount`, `umount`, `asr`, `bless`, `nvram`, `csrutil`, `shutdown`, `reboot`, `halt`, `softwareupdate`, `installer`, `pmset`, `scutil`, `networksetup`, `ifconfig`, `route`, `kill`, `killall`, `pkill`, `rm`, `rmdir`, `dd`

**Ausgeschlossen, Bildschirm, Zwischenablage, Fenster des Nutzers:** `screencapture`, `pbcopy`, `pbpaste`, `open`

### Noch nicht zugeordnet (1536 von 1631)

Vor einer Karte je Werkzeug einzeln zu prüfen (Handbuch, Nebenwirkungen).

`/bin` (22): `[` `cat` `chmod` `date` `df` `echo` `ed` `expr` `hostname` `link` `ln` `ls` `pax` `ps` `pwd` `realpath` `sleep` `stty` `sync` `test` `unlink` `wait4path`

`/usr/bin` (856): `AssetCacheLocatorUtil` `AssetCacheManagerUtil` `AssetCacheTetheratorUtil` `DeRez` `GetFileInfo` `IOAccelMemory` `IOMFB_FDR_Loader` `IOSDebug` `ResMerger` `Rez` `SafeEjectGPU` `SetFile` `SplitForks` `aa` `actool` `aea` `afclip` `afhash` `afida` `afktool` `afplay` `afscexpand` `agentxtrap` `agvtool` `alias` `app-sso` `applesingle` `apply` `apropos` `ar` `arch` `as` `asa` `assetutil` `atos` `atq` `atrm` `atsutil` `automationmodetool` `automator` `auval` `auvaltool` `avbanalyse` `avbdiagnose` `avbutil` `avconvert` `avmediainfo` `avmetareadwrite` `b64decode` `b64encode` `banner` `basename` `bashbug` `batch` `bc` `bg` `binhex` `binhex.pl` `binhex5.34.pl` `bintrans` `bioutil` `bison` `bitesize.d` `bm4` `bputil` `brctl` `bsdtar` `bspatch` `bundle` `bundler` `bunzip2` `bzcat` `bzcmp` `bzdiff` `bzegrep` `bzfgrep` `bzgrep` `bzip2recover` `bzless` `bzmore` `c++` `c++filt` `c89` `c99` `caffeinate` `cal` `calendar` `cancel` `cap_mkdb` `captoinfo` `cc` `cd` `certtool` `chflags` `chfn` `chgrp` `chpass` `chsh` `cksum` `clang` `clang++` `clangd` `clear` `cmp` `cmpdylib` `codecctl` `codesign_allocate` `col` `colldef` `colrm` `column` `comm` `command` `compress` `compression_tool` `config_data` `config_data5.34` `corelist` `corelist5.34` `cpan` `cpan5.34` `cpio` `cpp` `cpu_profiler.d` `cpuctl` `cpuwalk.d` `crc32` `crc325.34` `creatbyproc.d` `crlrefresh` `csfdiagnose` `csplit` `csreq` `ctags` `ctf_insert` `cu` `cups-config` `cupstestppd` `curl-config` `cut` `cvaffinity` `cvcp` `cvmkdir` `cvmkfile` `dappprof` `dapptrace` `db_archive` `db_checkpoint` `db_codegen` `db_deadlock` `db_dump` `db_hotbackup` `db_load` `db_printlog` `db_recover` `db_stat` `db_upgrade` `db_verify` `dbicadmin` `dbicadmin5.34` `dbilogstrip` `dbilogstrip5.34` `dbiprof` `dbiprof5.34` `dbiproxy` `dbiproxy5.34` `dc` `dddiagnose` `debinhex.pl` `debinhex5.34.pl` `delv` `demandoc` `derq` `desdp` `devmodectl` `diagnose-fu` `diff` `diff3` `diffstat` `dig` `dirname` `dispqlen.d` `dist_package_tool` `dmc` `dns-sd` `drutil` `dscacheutil` `dserr` `dsexport` `dsimport` `dsmemberutil` `dsymutil` `dtruss` `du` `dwarfdump` `dyld_info` `dyld_usage` `egrep` `enc2xs` `enc2xs5.34` `encguess` `encguess5.34` `encode_keychange` `erb` `errinfo` `eslogger` `ex` `execsnoop` `expand` `expect` `eyapp` `eyapp5.34` `false` `fc` `fddist` `fdesetup` `fg` `fgrep` `filebyproc.d` `fileproviderctl` `filtercalltree` `findrule` `findrule5.34` `finger` `fixproc` `flex` `flex++` `fmt` `fold` `fontrestore` `footprint` `fping` `fs_usage` `funzip` `fuser` `g++` `gatherheaderdoc` `gcc` `gcore` `gcov` `gem` `gen_bridge_metadata` `gencat` `genstrings` `getconf` `getopt` `getopts` `git-receive-pack` `git-shell` `git-upload-archive` `git-upload-pack` `gktool` `gm4` `gnumake` `gperf` `grep` `groups` `gunzip` `gzcat` `gzexe` `h2ph` `h2ph5.34` `h2xs` `h2xs5.34` `hash` `hdid` `hdxml2manxml` `head` `headerdoc2html` `heap` `hexdump` `hidutil` `hiutil` `host` `hostinfo` `hotspot.d` `hpmdiagnose` `htmltree` `htmltree5.34` `ibtool` `ictool` `id` `imptrace` `indent` `infocmp` `infotocap` `install` `install_name_tool` `instmodsh` `instmodsh5.34` `iofile.d` `iofileb.d` `iopattern` `iopending` `iosnoop` `iotop` `ip2cc` `ip2cc5.34` `ipcount` `ipcount5.34` `ipcrm` `ipcs` `iperf3-darwin` `ippeveprinter` `ippfind` `ipptool` `iptab` `iptab5.34` `irb` `jar` `jarsigner` `java` `javac` `javadoc` `javap` `javaws` `jcmd` `jconsole` `jcontrol` `jdb` `jdeps` `jhsdb` `jimage` `jinfo` `jjs` `jlink` `jmap` `jobs` `join` `jot` `jpackage` `jps` `jq` `jrunscript` `jshell` `json_pp` `json_pp5.34` `json_xs` `json_xs5.34` `jstack` `jstat` `jstatd` `kcc` `kdestroy` `kextutil` `keychain-access` `keytool` `kgetcred` `kill.d` `kinit` `klist` `kmutil` `kpasswd` `krb5-config` `kswitch` `ktrace` `lam` `last` `lastcomm` `lastwords` `latency` `layerutil` `ld` `ldapadd` `ldapcompare` `ldapdelete` `ldapexop` `ldapmodify` `ldapmodrdn` `ldappasswd` `ldapsearch` `ldapurl` `ldapwhoami` `leaks` `leave` `less` `lessecho` `lex` `libnetcfg` `libnetcfg5.34` `libtool` `lipo` `lldb` `llvm-g++` `llvm-gcc` `loads.d` `locale` `localedef` `locate` `lockf` `lockstat` `log` `logger` `logname` `look` `lorder` `lp` `lpoptions` `lpq` `lpr` `lprm` `lpstat` `lsappinfo` `lsbom` `lskq` `lsm` `lsmp` `lsvfs` `lwp-download` `lwp-download5.34` `lwp-dump` `lwp-dump5.34` `lwp-mirror` `lwp-mirror5.34` `lwp-request` `lwp-request5.34` `m4` `macbinary` `macerror` `macerror5.34` `machine` `macoserror` `mail` `mailq` `mailx` `malloc_history` `man` `mandoc` `mandoc_soelim` `manpath` `mcxquery` `mcxrefresh` `mddiagnose` `mdfind` `mdimport` `mdls` `mdutil` `memory_pressure` `mesg` `mg` `mib2c` `mib2c-update` `mig` `mkbom` `mkfifo` `mklocale` `mktemp` `mnthome` `modelcatalogdump` `modelmanagerdump` `moose-outdated` `moose-outdated5.34` `more` `mp2bug` `mpsgraphtool` `nano` `nbdst` `ncal` `ncctl` `ncdestroy` `ncinit` `nclist` `ncurses5.4-config` `net-server` `net-server5.34` `net-snmp-cert` `net-snmp-config` `net-snmp-create-v3-user` `nettop` `networkQuality` `newaliases` `newgrp` `newproc.d` `nfsstat` `nice` `nl` `nm` `nmedit` `nohup` `notifyutil` `nscurl` `nslookup` `nsupdate` `objdump` `ocspcheck` `od` `odutil` `opendiff` `opensnoop` `openssl` `orbd` `osadecompile` `osalang` `otool` `pack200` `package-stash-conflicts` `package-stash-conflicts5.34` `pagesize` `pagestuff` `par.pl` `par5.34.pl` `parl` `parl5.34` `parldyn` `parldyn5.34` `paste` `patch` `pathchk` `pathopens.d` `pcap-config` `pcsctest` `perl5.34` `perlbug` `perlbug5.34` `perldoc` `perldoc5.34` `perlivp` `perlivp5.34` `perlthanks` `perlthanks5.34` `pgrep` `pico` `piconv` `piconv5.34` `pidpersec.d` `pip3` `pkgbuild` `pl` `pl2pm` `pl2pm5.34` `plockstat` `pluginkit` `pod2html` `pod2html5.34` `pod2man` `pod2man5.34` `pod2readme` `pod2readme5.34` `pod2text` `pod2text5.34` `pod2usage` `pod2usage5.34` `podchecker` `podchecker5.34` `policytool` `power_report.sh` `powermetrics` `pp` `pp5.34` `ppdc` `ppdhtml` `ppdi` `ppdmerge` `ppdpo` `pr` `priclass.d` `pridist.d` `printenv` `printf` `procsystime` `productbuild` `productsign` `prove` `prove5.34` `psm` `ptar` `ptar5.34` `ptardiff` `ptardiff5.34` `ptargrep` `ptargrep5.34` `pwpolicy` `qlmanage` `quota` `rails` `rake` `ranlib` `rdoc` `read` `readlink` `renice` `reset` `resolveLinks` `rev` `ri` `rmic` `rmid` `rmiregistry` `rpcgen` `rs` `rsync` `rview` `rvim` `rwbypid.d` `rwbytype.d` `rwsnoop` `safaridriver` `sample` `sampleproc` `sandbox-exec` `sc_usage` `scandeps.pl` `scandeps5.34.pl` `screen` `script` `sdef` `sdiff` `sdp` `sdx` `sed` `seeksize.d` `segedit` `seq` `serialver` `servertool` `setregion` `setuids.d` `sfltool` `shar` `shasum5.34` `shazam` `shlock` `shortcuts` `showmount` `sigdist.d` `size` `slogin` `smbutil` `snfsdefrag` `snmp-bridge-mib` `snmpbulkget` `snmpbulkwalk` `snmpconf` `snmpdelta` `snmpdf` `snmpget` `snmpgetnext` `snmpinform` `snmpnetstat` `snmpset` `snmpstatus` `snmptable` `snmptest` `snmptranslate` `snmptrap` `snmpusm` `snmpvacm` `snmpwalk` `sntp` `sort` `sourcekit-lsp` `spfd` `spfd5.34` `spfquery` `spfquery5.34` `splain` `splain5.34` `sqlite3` `ssh-add` `ssh-agent` `ssh-copy-id` `ssh-keygen` `ssh-keyscan` `stapler` `streamzip` `streamzip5.34` `stringdups` `strings` `strip` `stz` `sum` `sw_vers` `swcutil` `swift-inspect` `swiftc` `symbols` `symbolscache` `syscallbypid.d` `syscallbyproc.d` `syscallbysysc.d` `sysdiagnose` `syslog` `syspolicy_check` `system-override` `systemextensionsctl` `tab2space` `tabs` `tail` `tailspin` `talk` `taskinfo` `tbtdiagnose` `tclsh` `tclsh8.5` `tee` `test-yaml` `test-yaml5.34` `tftp` `thermal` `tic` `tidy` `tidy_changelog` `tidy_changelog5.34` `tiff2icns` `time` `timer_analyser.d` `timerfires` `timesyncanalyse` `tkcon` `tkmib` `tkpp` `tkpp5.34` `tmdiagnose` `tmutil` `tnameserv` `toe` `top` `tops` `topsyscall` `topsysproc` `touch` `tput` `tr` `trace` `traptoemail` `trash` `treereg` `treereg5.34` `trimforce` `true` `truncate` `trustcachectl` `tset` `tsort` `tty` `type` `ul` `ulimit` `umask` `umtool` `unalias` `uname` `uncompress` `unexpand` `unifdef` `unifdefall` `uniq` `units` `unpack200` `unvis` `unzipsfx` `update_dyld_shared_cache` `update_mcdp29xx` `uptime` `usbcfwflasher` `usbdiagnose` `usdcat` `usdchecker` `usdcrush` `usdextract` `usdrecord` `usdtree` `usdzip` `users` `uttype` `uucp` `uudecode` `uuencode` `uulog` `uuname` `uupick` `uustat` `uuto` `uux` `vi` `view` `viewdiagnostic` `vim` `vimdiff` `vimtutor` `vis` `vm_stat` `vmmap` `vtool` `w` `wait` `wall` `wc` `wdutil` `what` `whatis` `whereis` `which` `who` `whoami` `whois` `wish` `wish8.5` `write` `xar` `xcdebug` `xcode-select` `xcodebuild` `xcrun` `xcscontrol` `xcsdiagnose` `xctrace` `xed` `xgettext.pl` `xgettext5.34.pl` `xip` `xml2-config` `xml2man` `xmlcatalog` `xmllint` `xpath` `xpath5.34` `xprotect` `xslt-config` `xsltproc` `xsubpp` `xsubpp5.34` `xxd` `yaa` `yacc` `yamlpp-events` `yamlpp-events5.34` `yamlpp-highlight` `yamlpp-highlight5.34` `yamlpp-load` `yamlpp-load-dump` `yamlpp-load-dump5.34` `yamlpp-load5.34` `yamlpp-parse-emit` `yamlpp-parse-emit5.34` `yapp` `yapp5.34` `yes` `zcat` `zcmp` `zdiff` `zegrep` `zfgrep` `zforce` `zgrep` `zipcloak` `zipdetails` `zipdetails5.34` `zipgrep` `zipinfo` `zipnote` `zipsplit` `zless` `zmore` `znew` `zprint`

`/sbin` (64): `apfs_hfs_convert` `apfs_unlockfv` `disklabel` `dmesg` `dynamic_pager` `fibreconfig` `fsck` `fsck_apfs` `fsck_cs` `fsck_exfat` `fsck_fskit` `fsck_hfs` `fsck_msdos` `fsck_udf` `fstyp` `fstyp_hfs` `fstyp_msdos` `fstyp_ntfs` `fstyp_udf` `kextload` `kextunload` `launchd` `md5sum` `mknod` `mount_9p` `mount_acfs` `mount_afp` `mount_apfs` `mount_cd9660` `mount_cddafs` `mount_devfs` `mount_exfat` `mount_fdesc` `mount_ftp` `mount_hfs` `mount_msdos` `mount_nfs` `mount_smbfs` `mount_tmpfs` `mount_udf` `mount_virtiofs` `mount_webdav` `mpioutil` `newfs_exfat` `newfs_fskit` `newfs_msdos` `newfs_udf` `nfsd` `nfsiod` `nologin` `pfctl` `ping` `ping6` `quotacheck` `sha1` `sha1sum` `sha224` `sha224sum` `sha256` `sha256sum` `sha384` `sha384sum` `sha512` `sha512sum`

`/usr/sbin` (216): `BTLEServer` `BTLEServerAgent` `BlueTool` `BootCacheControl` `DevToolsSecurity` `DirectoryService` `KernelEventAgent` `PasswordService` `WirelessRadioManagerd` `ab` `ac` `accton` `amt` `apachectl` `appleh13camerad` `appleh16camerad` `appsleepd` `arp` `aslmanager` `audit` `auditd` `auditreduce` `authserver` `automount` `avbdeviced` `bluetoothd` `cfprefsd` `chat` `checkgid` `chown` `chroot` `ckksctl` `coreaudiod` `createhomedir` `cron` `cupsaccept` `cupsctl` `cupsd` `cupsdisable` `cupsenable` `cupsfilter` `cupsreject` `cvadmin` `cvdb` `cvdbset` `cvfsck` `cvfsdb` `cvfsid` `cvgather` `cvlabel` `cvmkfs` `cvupdatefs` `cvversions` `dbmmanage` `ddns-confgen` `dev_mkdb` `distnoted` `dnctl` `dot_clean` `dsconfigad` `dsconfigldap` `dseditgroup` `dsenableroot` `dtrace` `edquota` `envvars` `envvars-std` `fcgistarter` `fdisk` `filecoordinationd` `firmwarepasswd` `gpt` `graphicssession` `gssd` `hdik` `htcacheclean` `htdbm` `htdigest` `htpasswd` `httpd` `httpd-wrapper` `httxt2dbm` `iRATBW.mlmodelc` `ioalloccount` `ioclasscount` `ioreg` `iostat` `ipconfig` `kadmin` `kadmin.local` `kcditto` `kdcsetup` `kextcache` `kextfind` `kextlibs` `kextstat` `klist_cdhashes` `krbservicesetup` `ktutil` `languagesetup` `localemanager` `logresolve` `lpadmin` `lpc` `lpinfo` `lpmove` `lsof` `mDNSResponder` `mDNSResponderHelper` `mkextunpack` `mkfile` `mkpassdb` `mtree` `ndp` `netbiosd` `netstat` `newsyslog` `nfs4mapid` `nlcontrol` `notifyd` `ocspd` `otctl` `pdisk` `pkgutil` `postalias` `postcat` `postconf` `postdrop` `postfix` `postkick` `postlock` `postlog` `postmap` `postmulti` `postqueue` `postsuper` `pppd` `praudit` `purge` `pwd_mkdb` `quotaoff` `quotaon` `racoon` `rarpd` `repairHomePermissions` `repquota` `rotatelogs` `rpc.lockd` `rpc.statd` `rpcbind` `rpcinfo` `rtadvd` `sa` `sc_auth` `scselect` `securityd` `sendmail` `serverinfo` `setkey` `setquota` `sharing` `skywalkctl` `slapacl` `slapadd` `slapauth` `slapcat` `slapconfig` `slapdn` `slapindex` `slappasswd` `slapschema` `slaptest` `smbd` `smbdiagnose` `sndiskmove` `snmpd` `snmptrapd` `snquota` `sntpd` `spindump` `spray` `sshd` `sso_util` `sysctl` `syslogd` `system_profiler` `systemkeychain` `systemsetup` `systemsoundserverd` `systemstats` `taskpolicy` `tcpdump` `traceroute` `traceroute6` `tsig-keygen` `uasysdiagnose` `universalaccessd` `unsetpassword` `usernoted` `uuchk` `uucico` `uuconv` `uusched` `uuxqt` `vifs` `vipw` `visudo` `vpnd` `vsdbutil` `weakpass_edit` `wfsctl` `xartutil` `xsanctl` `xscertadmin` `zdump` `zic`

`/usr/libexec` (378): `ASPCarryLog` `AdvancedCommandsMigrator` `AirPlayXPCHelper` `AppleQEMUGuestAgent` `AppleVirtualPlatformHIDBridge` `ApplicationFirewall` `AssetCache` `AssetCacheAgent` `CSCSupportd` `ContainerMigrationService` `ContinuityCaptureAgent` `DataDetectorsLocalSources` `DataDetectorsSourceAccess` `DeveloperTools` `DuetActivityScheduler.momd` `DumpPanic` `FDERecoveryAgent` `FirmwareUpdateLauncher` `GKCentralCache.momd` `GamePolicyAgent` `IOAccelMemoryInfoCollector` `IOMFB_bics_daemon` `InternetSharing` `KeychainStasher` `MSUEarlyBootTask` `MTLAssetUpgraderD` `MiniTerm.app` `MobileGestaltHelper` `MobileStorageMounter` `NANDTaskScheduler` `NRDUpdated` `NVMeAgent` `PerfPowerServices` `PerfPowerServicesExtended` `PlistBuddy` `PowerUIAgent` `ReportMemoryException` `SidecarDisplayAgent` `SidecarRelay` `SmartCardServices` `TouchBarServer` `USBAgent` `UserEventAgent` `WiFiStallDetect.mlmodelc` `_OSHighBatteryDrainHighChargeDurationModel.mlmodelc` `_OSHighBatteryDrainLowChargeDurationModel.mlmodelc` `adprivacyd` `airportd` `amfid` `amsdstat` `aned` `aneuserd` `aonsensed` `apache2` `apfsd` `appleaccountd` `appleidsetupd` `applekeystored` `applessdstatistics` `asktod` `assessmentagent` `atcrtcomm` `atrun` `attach_automation_image` `attentionawarenessd` `audinstaller` `audioanalyticsd` `audioclocksyncd` `audiomxd` `authopen` `autofsd` `automation_trampoline` `automountd` `avconferenced` `backgroundassets.user` `betaenrollmentagent` `betaenrollmentd` `biomesyncd` `biometrickitd` `bluetoothuserd` `bootinstalld` `bootpd` `bubbled` `cameracaptured` `captiveagent` `cc_fips_test` `checkLocalKDC` `chkpasswd` `ciphermld` `cloudconfigurationd` `colorsync.displayservices` `colorsyncd` `companiond` `configd` `configureLocalKDC` `containermanagerd` `containermanagerd_system` `corebrightnessd` `corebrightnessdiag` `corecaptured` `coredatad` `coreduetd` `corercd` `corestoraged` `corestoragehelperd` `countryd` `create_automation_image_overlay` `cryptexd` `cups` `dasd` `datastored` `dhcp6d` `diagnosticd` `diagnosticextensionsd` `diagnosticspushd` `dirhelper` `dirs_cleaner` `diskarbitrationd` `diskimagesiod` `diskmanagementstartup` `displaypolicyd` `dmd` `dp2hdmiupdater` `dpdkswitchd` `dprivacyd` `dspluginhelperd` `dtfetchsymbolsd` `duetexpertd` `efi-dump-logs` `efiupdater` `eligibilityd` `endpointsecurityd` `engageOnPlugin.mlmodelc` `eoshostd` `fairplaydeviceidentityd` `fax` `feedback` `feedbackd` `findmybeaconingd` `findmydevice-user-agent` `findmydeviced` `findmylocateagent` `firmwaresyncd` `fskit_agent` `fskit_helper` `fskitd` `ftp-proxy` `gamecontrolleragentd` `gamecontrollerd` `gamed` `gamepolicyd` `getPPDVersion` `getty` `gkreport` `gputoolsserviced` `griddatad` `handwritingd` `hidd` `historicalaudiod` `icloudmailagent` `ifcstart` `init_data_protection` `init_exclavekit` `init_featureflags` `inputanalyticsd` `installer-core` `intelligentroutingd` `ioupsd` `ippusbd` `java_home` `jetsam_priority` `kcgend` `kcproxy` `kdumpd` `kernelmanager_helper` `kernelmanagerd` `keybagd` `keyboardservicesd` `keychainsharingmessagingd` `knowledge-agent` `kuncd` `languageassetd` `lightsoutmanagementd` `linkd` `locate.bigram` `locate.code` `locate.concatdb` `locate.mklocatedb` `locate.updatedb` `locationaccessstored` `locationd` `logd` `logd_helper` `logd_reporter` `loginitemregisterd` `logkextloadsd` `longDurationModel.mlmodelc` `lsd` `makewhatis` `makewhatis.local` `managedeventsd` `mc_notifier` `mcxalr` `mdmclient` `metrickitd` `micactivityd` `microstackshot` `migrateLocalKDC` `milod` `misagent` `mlhostd` `mlruntimed` `mmaintenanced` `mobile_obliterator` `mobile_storage_proxy` `mobileactivationd` `mobileassetd` `modelmanagerd` `mount_url` `msutil` `multiversed` `natpmpd` `naturallanguaged` `neagent` `nearbyd` `nehelper` `nesessionmanager` `netbootdisk` `networkserviceproxy` `nexusd` `nfcd` `nlcd` `notification_proxy` `nsurlsessiond` `ntalkd` `od_user_homes` `odproxyd` `online-auth-agent` `opendirectoryd` `osaapplet` `ospredictiond` `otherbsd` `path_helper` `pboard` `pcapd` `pcsstatus` `pfd` `pkd` `pkreporter` `pmudiagnose` `powerdatad` `powerexperienced` `powerlogHelperd` `prng_seedctl` `proactived` `proactiveeventtrackerd` `productutil` `promotedcontentd` `psfupdater` `ptpcamerad` `rapportd` `relatived` `remindd` `remotectl` `remoted` `replayd` `reset-ssh-configuration` `retimerd` `rootless-init` `rosetta` `routined` `rpc.rquotad` `rpcsvchost` `rtcreportingd` `runningboardd` `sandboxd` `scsid` `sdfwupdater` `searchpartyd` `searchpartyuseragent` `secd` `secinitd` `security-checksystem` `security-sysdiagnose` `security_authtrampoline` `securityd_system` `securityuploadd` `seld` `seputil` `seserviced` `sftp-server` `sharingd` `shortDurationModel.mlmodelc` `signpost_reporter` `siriknowledged` `slapconfig-keygen` `slapd` `smb-migrate-preferences` `smb-sync-preferences` `smcDiagnose` `smcupdater` `smd` `spindump_agent` `sportsd` `srp-mdns-proxy` `ssdupdater` `ssh-apple-pkcs11` `ssh-keysign` `ssh-pkcs11-helper` `ssh-sk-helper` `sshd-keygen-wrapper` `sshd-session` `startupdiskhelper` `storagekitd` `studentd` `swcd` `swtransparency-sysdiagnose` `swtransparencyd` `symptomsd` `symptomsd-diag` `sysdiagnose_helper` `sysdiagnosed` `sysmond` `syspolicyd` `systemstats_boot` `tailspind` `taskgated` `taskgated-helper` `teslad` `testmanagerd` `textcontextd` `textunderstandingd` `tftpd` `thermald` `thermalmonitord` `timed` `tipsd` `tmp_cleaner` `tracd` `transparency-sysdiagnose` `transparencyStaticKey` `transparencyd` `triald` `triald_system` `trustd` `trustdFileHelper` `tzd` `tzinit` `tzlinkd` `tznotify` `uarppersonalizationd` `ucupdate` `undoServerAppDNSPrefs` `upsshutdown` `usbctelemetryd` `usbcupdater` `usbd` `usermanagerd` `usermanagerhelper` `vbiosupdater` `videosubscriptionsd` `wallpaperexportd` `warmd` `warmd_agent` `watchdogd` `wfs` `wifiFirmwareLoader` `wifianalyticsd` `wifip2pd` `wifivelocityd` `wps` `wspd` `x11-select` `xartstorageremoted` `xpcproxy` `xpcroleaccountd` `xscertd` `xscertd-helper`
