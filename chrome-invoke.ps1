param([int]$BrowserId, [string]$Pattern)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$ae=[System.Windows.Automation.AutomationElement]
$scope=[System.Windows.Automation.TreeScope]
$match=New-Object System.Windows.Automation.PropertyCondition($ae::ProcessIdProperty,$BrowserId)
$windows=$ae::RootElement.FindAll($scope::Children,$match)
Write-Output "Browser windows $($windows.Count)"
foreach($window in $windows) {
        $condition=[System.Windows.Automation.Condition]::TrueCondition
        foreach($element in $window.FindAll($scope::Descendants,$condition)){
            $label=$element.Current.Name
            if($label -match 'Zeph|Extension') { Write-Output "$($element.Current.ControlType.ProgrammaticName) $label" }
            if($label -match $Pattern -and !$element.Current.IsOffscreen){
                $rect=$element.Current.BoundingRectangle
                Write-Output ("TARGET {0} {1}" -f [int]($rect.Left+$rect.Width/2),[int]($rect.Top+$rect.Height/2))
                exit 0
            }
        }
}
exit 1
