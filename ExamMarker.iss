[Setup]
AppName=Exam Marker
AppVersion=1.0
DefaultDirName={autopf}\Exam Marker
DefaultGroupName=Exam Marker
OutputDir=installer
OutputBaseFilename=ExamMarkerSetup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Files]
Source: "dist\ExamMarker\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\Exam Marker"; Filename: "{app}\ExamMarker.exe"
Name: "{autodesktop}\Exam Marker"; Filename: "{app}\ExamMarker.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ExamMarker.exe"; Description: "Launch Exam Marker"; Flags: nowait postinstall skipifsilent