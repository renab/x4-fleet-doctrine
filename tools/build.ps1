param([Parameter(Mandatory)][string]$Libraries,[switch]$SkipArchive)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
function Test-GameXml([xml]$Document,[string]$SchemaName) {
    $schemas=[System.Xml.Schema.XmlSchemaSet]::new()
    $schemas.XmlResolver=[System.Xml.XmlUrlResolver]::new()
    [void]$schemas.Add($null,(Resolve-Path (Join-Path $Libraries $SchemaName)).Path)
    $schemas.Compile()
    $Document.Schemas=$schemas
    $Document.Validate($null)
}
$root='fleet_doctrine'
& "$PSScriptRoot/validate-ai.ps1" $Libraries
$expected=@('content.xml','ui.xml','md/JFD_Observer.xml','md/JFD_Groups.xml','md/JFD_Combat.xml','md/JFD_Replacements.xml','ui/groups.lua','aiscripts/fight.attack.object.capital.xml','aiscripts/interrupt.attacked.xml','aiscripts/order.fight.escort.xml','libraries/influenceconfigurations.xml')
$expected+=@(Get-Content tools/authority.json -Raw|ConvertFrom-Json)
$base=(Resolve-Path $root).Path
$sources=Get-ChildItem $base -Recurse -File -Force
if(Compare-Object $expected @($sources|ForEach-Object {[IO.Path]::GetRelativePath($base,$_.FullName).Replace('\','/')})){throw 'Unexpected payload'}
foreach($file in $sources){
    $payload=Get-Content $file.FullName -Raw
    if($file.Name -eq 'renab_boarding.xml'){
        $payload=$payload -replace '<set_turret_targets object="[$][A-Za-z.0-9_$]+"/>',''
    }
    if($payload -match 'JFR_|renab_jfr|<cancel_orders|<set_object_commander|<set_object_shield|<set_turret'){throw "Unsafe payload $file"}
}
Get-ChildItem "$root/md/*.xml" | ForEach-Object {
    [xml]$doc=Get-Content $_.FullName -Raw
    if($doc.mdscript){Test-GameXml $doc md.xsd}elseif(!$doc.diff){throw 'Unknown MD root'}
}
Get-ChildItem "$root/aiscripts/*.xml" | ForEach-Object {
    [xml]$doc=Get-Content $_.FullName -Raw
    if($doc.aiscript){Test-GameXml $doc aiscripts.xsd}elseif(!$doc.diff){throw 'Unknown AI root'}
}
[xml]$manifest=Get-Content "$root/content.xml" -Raw
if($manifest.content.enabled -ne '0' -or $manifest.content.id -ne 'josh_fleet_doctrine'){throw 'Unexpected package'}
[xml]$addon=Get-Content "$root/ui.xml" -Raw
if(($addon.addon.environment.file.name -join ",") -ne "ui/groups.lua,ui/factions.lua,ui/siege.lua"){throw 'Adapter missing'}
if($manifest.content.id -ne 'josh_fleet_doctrine' -or $manifest.content.enabled -ne '0' -or $manifest.content.save -ne '0'){throw 'Unexpected extension identity or defaults'}
if($manifest.SelectNodes('/content/dependency').Count -ne 3 -or !$manifest.SelectSingleNode('/content/dependency[@id="DeadAirAITweaks_kuerteeAttackAITweaks" and @optional="true"]') -or !$manifest.SelectSingleNode('/content/dependency[not(@id) and @version="800"]') -or !$manifest.SelectSingleNode('/content/dependency[@id="SW Interworlds" and @version="091" and not(@optional)]')){throw 'Expected X4 800 and SW Interworlds 091'}
if(!(Get-Content "$root/md/JFD_Observer.xml" -Raw).Contains("load v$($manifest.content.version) ")){throw 'Observer version mismatch'}
if(!$SkipArchive){
    $version=$manifest.content.version
    if($version -notmatch '^[0-9]{3}$'){throw 'Unexpected preview version'}
    $zipPath="Fleet-Doctrine-"+$version.Substring(0,1)+"."+$version.Substring(1)+".zip"
    $proof="tests/kaelith/trial$version/payload.json"
    if(Test-Path $proof){
        if((Get-FileHash $zipPath).Hash -ne (Get-Content $proof -Raw|ConvertFrom-Json).package){throw 'Archived release changed'}
    }else{Compress-Archive -Path $root -DestinationPath $zipPath -Force}
    $archive=[IO.Compression.ZipFile]::OpenRead((Resolve-Path $zipPath).Path)
    try{
        $files=@($archive.Entries|Where-Object Name)
        if($files.Count -ne $expected.Count){throw 'Unexpected archive size'}
        foreach($name in $expected){
            $stream=$archive.GetEntry("$root/$name").Open()
            try{if((Get-FileHash -InputStream $stream).Hash -ne (Get-FileHash "$root/$name").Hash){throw "Archive mismatch $name"}}finally{$stream.Dispose()}
        }
    }finally{$archive.Dispose()}
    "Verified all $($files.Count) archive entries."
}


