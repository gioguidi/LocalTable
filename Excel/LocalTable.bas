Attribute VB_Name = "LocalTable"
Option Explicit

Public Sub LTClipboardClick(ByVal control As IRibbonControl)
    LocalTableFromClipboard
End Sub

Public Sub LTFileClick(ByVal control As IRibbonControl)
    LocalTableFromFile
End Sub

Public Sub LocalTableFromClipboard()
    ReadPicture "clipboard"
End Sub

Public Sub LocalTableFromFile()
    ReadPicture "file"
End Sub

Private Sub ReadPicture(ByVal mode As String)
    Dim first As Range, dest As Range, sheet As Worksheet
    Dim reply As String, lines As Variant, fields As Variant
    Dim grid() As Variant, percent() As Boolean
    Dim nr As Long, nc As Long, r As Long, c As Long
    Dim token As String, merged As Variant, wrote As Boolean
    On Error GoTo Failed
    If ActiveWorkbook Is Nothing Then GoTo PickCell
    If TypeName(ActiveSheet) <> "Worksheet" Then GoTo PickCell
    If TypeName(Selection) <> "Range" Then GoTo PickCell
    Set sheet = ActiveSheet
    Set first = ActiveCell
    If sheet.Parent.ReadOnly Or sheet.ProtectContents Then
        MsgBox "Choose a writable, unprotected worksheet.", vbInformation, "LocalTable"
        Exit Sub
    End If
    If Application.CountA(first) > 0 Or first.MergeCells Then GoTo Occupied
    reply = AppleScriptTask("LocalTable.applescript", "readTable", mode & "|" & first.Address(False, False))
    If Len(reply) = 0 Or reply = "CANCEL" Then Exit Sub
    If Left$(reply, 6) = "ERROR|" Then
        MsgBox Mid$(reply, 7), vbExclamation, "LocalTable"
        Exit Sub
    End If
    reply = Replace(Replace(reply, vbCrLf, vbLf), vbCr, vbLf)
    lines = Split(reply, vbLf)
    If lines(0) <> "LT1" Or UBound(lines) < 2 Then GoTo BadData
    If lines(UBound(lines)) <> "END" Then GoTo BadData
    nr = UBound(lines) - 1
    nc = UBound(Split(lines(1), vbTab)) + 1
    If nc < 1 Then GoTo BadData
    If first.Row + nr - 1 > sheet.Rows.Count Or first.Column + nc - 1 > sheet.Columns.Count Then
        MsgBox "This table would extend past the edge of the sheet.", vbInformation, "LocalTable"
        Exit Sub
    End If
    Set dest = first.Resize(nr, nc)
    merged = dest.MergeCells
    If IsNull(merged) Then GoTo Occupied
    If merged Or Application.CountA(dest) > 0 Then GoTo Occupied
    ReDim grid(1 To nr, 1 To nc)
    ReDim percent(1 To nr, 1 To nc)
    For r = 1 To nr
        fields = Split(lines(r), vbTab)
        If UBound(fields) + 1 <> nc Then GoTo BadData
        For c = 1 To nc
            token = fields(c - 1)
            Select Case Left$(token, 1)
                Case "B"
                    grid(r, c) = Empty
                Case "T"
                    ' The leading apostrophe protects literal text from formula/date conversion.
                    grid(r, c) = "'" & Mid$(token, 2)
                Case "N", "P"
                    grid(r, c) = Val(Mid$(token, 2))
                    percent(r, c) = (Left$(token, 1) = "P")
                Case Else
                    GoTo BadData
            End Select
        Next c
    Next r
    If Not (ActiveSheet Is sheet) Then GoTo PickCell
    dest.Value2 = grid
    wrote = True
    For r = 1 To nr
        For c = 1 To nc
            If percent(r, c) Then dest.Cells(r, c).NumberFormat = "0.00%"
        Next c
    Next r
    Exit Sub
PickCell:
    MsgBox "Select the first empty cell on a worksheet and try again.", vbInformation, "LocalTable"
    Exit Sub
Occupied:
    MsgBox "The destination contains data or merged cells. Choose a blank area. Nothing was inserted.", vbInformation, "LocalTable"
    Exit Sub
BadData:
    MsgBox "The result was incomplete. Try a smaller crop. Nothing was inserted.", vbExclamation, "LocalTable"
    Exit Sub
Failed:
    If wrote Then
        MsgBox "Values were inserted, but Excel could not format all percentages.", vbExclamation, "LocalTable"
    Else
        MsgBox "Excel could not import this picture. " & Err.Description, vbExclamation, "LocalTable"
    End If
End Sub
