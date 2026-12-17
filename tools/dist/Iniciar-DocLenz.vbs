Option Explicit

Dim WshShell, fso, scriptDir, appRoot, batPath, commandLine, index
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
appRoot = fso.GetParentFolderName(fso.GetParentFolderName(scriptDir))
batPath = fso.BuildPath(scriptDir, "Iniciar-DocLenz.bat")
If Not fso.FileExists(batPath) Then
  WScript.Quit 1
End If

commandLine = Chr(34) & batPath & Chr(34)
For index = 0 To WScript.Arguments.Count - 1
  commandLine = commandLine & " " & QuoteArgument(WScript.Arguments(index))
Next

WshShell.CurrentDirectory = appRoot
WshShell.Run commandLine, 0, False
WScript.Quit 0

Function QuoteArgument(value)
  Dim result, position, character, backslashes
  If Len(value) = 0 Then
    QuoteArgument = Chr(34) & Chr(34)
    Exit Function
  End If
  result = ""
  backslashes = 0
  For position = 1 To Len(value)
    character = Mid(value, position, 1)
    If character = Chr(92) Then
      backslashes = backslashes + 1
    ElseIf character = Chr(34) Then
      result = result & String(backslashes * 2 + 1, Chr(92)) & Chr(34)
      backslashes = 0
    Else
      If backslashes > 0 Then
        result = result & String(backslashes, Chr(92))
        backslashes = 0
      End If
      result = result & character
    End If
  Next
  If backslashes > 0 Then
    result = result & String(backslashes * 2, Chr(92))
  End If
  QuoteArgument = Chr(34) & result & Chr(34)
End Function
