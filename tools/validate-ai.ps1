param([Parameter(Mandatory)][string]$Libraries)
$ErrorActionPreference='Stop'
$path=Join-Path $PSScriptRoot '../fleet_doctrine/aiscripts/fight.attack.object.capital.xml'
[xml]$diff=Get-Content -LiteralPath $path -Raw
$merged=Join-Path $Libraries '../../../merged/aiscripts/fight.attack.object.capital.xml'
if((Get-FileHash $merged).Hash -ne 'FE4BA77051D1A213C0FE082BF79D0118E586277999007FAB979D5B130BE8F611'){throw 'Re-audit merged capital AI'}
foreach($file in $merged,(Join-Path $Libraries '../aiscripts/fight.attack.object.capital.xml')){
    [xml]$doc=Get-Content -LiteralPath $file -Raw
    $changes=$diff.SelectNodes('/diff/replace')
    if($changes.Count -ne 1 -or $changes[0].LocalName -ne 'replace'){throw 'Expect one relay replacement'}
    $matchesFound=$doc.SelectNodes($changes[0].sel)
    if($matchesFound.Count -ne 1){throw 'Ambiguous relay selector'}
    $old=$matchesFound[0]
    if(!$old.SelectSingleNode("ancestor::handler/conditions//event_object_signalled[@param=""'attack'""]")){throw 'Not an attack handler'}
    $new=$doc.ImportNode($changes[0].FirstChild,$true)
    if($new.SelectNodes('.//signal_objects').Count -ne 2){throw 'Unexpected relay branches'}
    foreach($node in $new.SelectNodes('.//signal_objects')){
        if($old.OuterXml -ne $node.OuterXml){throw 'Native forwarding changed'}
    }
    [void]$old.ParentNode.ReplaceChild($new,$old)
    $schemas=[System.Xml.Schema.XmlSchemaSet]::new()
    $schemas.XmlResolver=[System.Xml.XmlUrlResolver]::new()
    [void]$schemas.Add($null,(Resolve-Path (Join-Path $Libraries 'aiscripts.xsd')).Path)
    $schemas.Compile()
    $gate=$diff.SelectSingleNode("/diff/add[contains(@sel,'get_attackstrength')]")
    $where=$doc.SelectNodes($gate.sel)
    if($where.Count -ne 1 -or $where[0].GetAttribute('useforwardweapons') -cne '@$useforwardweapons and (player.age lt @$forwardweapontime)'){throw 'Forward weapon test changed'}
    foreach($action in $gate.ChildNodes){[void]$where[0].ParentNode.InsertBefore($doc.ImportNode($action,$true),$where[0])}
    $doc.Schemas=$schemas
    $doc.Validate($null)
}
'Validated both capital AI selectors, unchanged forwarding and merged schema.'


[xml]$escortPatch=Get-Content "$PSScriptRoot/../fleet_doctrine/aiscripts/order.fight.escort.xml" -Raw
$escortMerged=Join-Path $Libraries '../../../merged/aiscripts/order.fight.escort.xml'
if((Get-FileHash $escortMerged).Hash -ne 'A58B08ED26AA8FC74D7E2F5D31270BF63AEF131128FCAE49B9D1239A19A7A3EA'){throw 'Re-audit merged Escort AI'}
foreach($file in $escortMerged,(Join-Path $Libraries '../aiscripts/order.fight.escort.xml')){
    [xml]$doc=Get-Content -LiteralPath $file -Raw
    $orders=@($doc.SelectNodes('//create_order')|ForEach-Object OuterXml)
    foreach($change in $escortPatch.SelectNodes('/diff/add[@pos]')){
        $found=$doc.SelectNodes($change.sel)
        if($change.LocalName -ne 'add' -or $change.pos -ne 'before' -or $found.Count -ne 1){throw "Escort selector mismatch $($change.sel)"}
        foreach($node in $change.ChildNodes){
            [void]$found[0].ParentNode.InsertBefore($doc.ImportNode($node,$true),$found[0])
        }
    }
    if(Compare-Object $orders @($doc.SelectNodes('//create_order')|ForEach-Object OuterXml)){throw 'Native orders changed'}
    $doc.Schemas=$schemas
    $doc.Validate($null)
}
'Validated Escort gates and unchanged native order definitions.'

# Only the native attack decision may be deferred. Validate against the
# duplicate handler predicate introduced by the installed AI Tweaks diff.
[xml]$response=Get-Content "$PSScriptRoot/../fleet_doctrine/aiscripts/interrupt.attacked.xml" -Raw
$change=$response.SelectSingleNode('/diff/add')
if($change.pos -ne 'before' -or $change.SelectNodes('.//remove_value').Count -ne 1 -or $change.SelectSingleNode('.//remove_value').name -ne '$attackrespond'){throw 'Unexpected counterattack change'}
foreach($tweaked in $false,$true){
    [xml]$ai=Get-Content "$Libraries/../aiscripts/interrupt.attacked.xml" -Raw
    if($tweaked){
        [xml]$compat=Get-Content "$Libraries/../../../da_ku_ai_tweaks/loose/aiscripts/interrupt.attacked.xml" -Raw
        $addition=$compat.SelectSingleNode('/diff/add')
        $native=$ai.SelectSingleNode($addition.sel)
        [void]$native.ParentNode.InsertBefore($ai.ImportNode($addition.SelectSingleNode('do_if'),$true),$native)
    }
    $targets=$ai.SelectNodes($change.sel)
    if($targets.Count -ne 1){throw 'Ambiguous response hook'}
    $target=$targets[0]
    $before=$ai.OuterXml
    $branch=$target.ParentNode.InsertBefore($ai.ImportNode($change.SelectSingleNode('do_if'),$true),$target)
    $ai.Schemas=$schemas
    $ai.Validate($null)
    [void]$branch.ParentNode.RemoveChild($branch)
    if($ai.OuterXml -cne $before){throw 'Changed existing response actions'}
}
'Validated automatic counterattack selector with and without AI Tweaks attack predicate.'

# Resolve against the installed X4 automatic repair handler. No changes
# to the explicit order or to the separate ammunition and drone jobs.
[xml]$repairAI=Get-Content (Join-Path $Libraries '../aiscripts/interrupt.restock.xml') -Raw
[xml]$repairDiff=Get-Content (Join-Path $PSScriptRoot '../fleet_doctrine/aiscripts/interrupt.restock.xml') -Raw
foreach($item in $repairDiff.diff.add){
    $points=$repairAI.SelectNodes($item.sel)
    if($points.Count -ne 1){throw 'Ambiguous repair action'}
    $point=$points[0]
    if($item.type -eq '@chance'){
        if($point.HasAttribute('chance')){throw 'Native repair chance changed'}
        $point.SetAttribute('chance',$item.InnerText)
    }elseif($item.pos -eq 'before'){
        foreach($action in $item.ChildNodes){[void]$point.ParentNode.InsertBefore($repairAI.ImportNode($action,$true),$point)}
    }else{throw 'Unexpected repair patch'}
}
$repairAI.Schemas=$schemas
$repairAI.Validate($null)
'Validated automatic repair retry selector.'

# Validate the focused approach against both stock and installed movement.
[xml]$runDiff=Get-Content (Join-Path $PSScriptRoot '../fleet_doctrine/aiscripts/fight.attack.object.bigtarget.xml') -Raw
foreach($base in '../aiscripts','../../../merged/aiscripts'){
    [xml]$runAI=Get-Content (Join-Path $Libraries "$base/fight.attack.object.bigtarget.xml") -Raw
    # Check stock strictly. For the merged AI compare against the same
    # unmodified document (AI Tweaks adds non-schema param attributes).
    $runAI.Schemas=$schemas
    $failures=[System.Collections.Generic.List[string]]::new()
    $listener=[System.Xml.Schema.ValidationEventHandler]{param($sender,$eventArgs) $failures.Add($eventArgs.Message)}
    $runAI.Validate($listener)
    $baseline=$failures.ToArray()
    if($base -eq '../aiscripts' -and $baseline.Count){throw "Unexpected stock diagnostics: $baseline"}
    foreach($item in $runDiff.diff.add){
        if(!$item.sel.Contains('$movetarget')){continue}
        $points=$runAI.SelectNodes($item.sel)
        if($points.Count -ne 1 -or !$points[0].SelectSingleNode("ancestor::attention[@min='unknown']")){throw 'Ambiguous low attention movement'}
        $point=$points[0]
        if($item.pos -ne 'before' -or $point.LocalName -ne 'create_orientation' -or $point.PreviousSibling.GetAttribute('name') -ne '$locpos'){throw 'Re-audit reposition sequence'}
        if($item.SelectSingleNode('.//move_to|.//wait|.//run_script')){throw 'Blocking action would change save resume points'}
        foreach($action in $item.ChildNodes){[void]$point.ParentNode.InsertBefore($runAI.ImportNode($action,$true),$point)}
    }
    $failures.Clear()
    $runAI.Validate($listener)
    if(($baseline -join '
') -cne ($failures -join '
')){throw "Movement changed XSD diagnostics: $failures"}
}
'Validated focused low attention movement.'

[xml]$dockAI=Get-Content (Join-Path $Libraries '../aiscripts/order.dock.xml') -Raw
[xml]$dockPatch=Get-Content (Join-Path $PSScriptRoot '../fleet_doctrine/aiscripts/order.dock.xml') -Raw
$fail=$dockAI.SelectNodes($dockPatch.diff.add.sel)
if($fail.Count -ne 1){throw 'Re-audit dock failure handler'}
foreach($action in $dockPatch.diff.add.ChildNodes){[void]$fail[0].ParentNode.InsertBefore($dockAI.ImportNode($action,$true),$fail[0])}
$pathFlag=$dockAI.SelectNodes($dockPatch.diff.replace.sel)
if($pathFlag.Count -ne 1 -or $pathFlag[0].Value -ne '$internalorder'){throw 'Re-audit dock navigation gate'}
$pathFlag[0].Value=$dockPatch.diff.replace.InnerText
$dockAI.Schemas=$schemas
$dockAI.Validate($null)
'Validated automatic docking failure observation and fleet trade route.'
foreach($file in 'trade.find.commander.xml','order.trade.routine.xml'){
    [xml]$nativeTrade=Get-Content (Join-Path $Libraries "../aiscripts/$file") -Raw
    [xml]$tradePatch=Get-Content "fleet_doctrine/aiscripts/$file" -Raw
    $nativeTrade.Schemas=$schemas
    $failures.Clear()
    $nativeTrade.Validate($listener)
    $baselineTrade=@($failures)
    foreach($op in $tradePatch.diff.add){
        $point=$nativeTrade.SelectNodes($op.sel)
        if($point.Count -ne 1){throw "Trade selector ambiguous in $file"}
        $anchor=$point[0]
        foreach($child in $op.ChildNodes){
            $new=$nativeTrade.ImportNode($child,$true)
            if($op.pos -eq 'before'){[void]$anchor.ParentNode.InsertBefore($new,$anchor)}
            elseif($op.pos -eq 'after'){[void]$anchor.ParentNode.InsertAfter($new,$anchor);$anchor=$new}
            else{throw 'Unexpected trade selector position'}
        }
    }
    $failures.Clear()
    $nativeTrade.Validate($listener)
    if(($baselineTrade -join '|') -cne ($failures -join '|')){throw "Changed schema errors for $file $failures"}
}
'Validated native fleet trade selectors.'

[xml]$turnDiff=Get-Content (Join-Path $PSScriptRoot '../fleet_doctrine/aiscripts/move.attack.object.capital.xml') -Raw
foreach($base in '../aiscripts','../../../merged/aiscripts'){
    [xml]$turnAI=Get-Content (Join-Path $Libraries "$base/move.attack.object.capital.xml") -Raw
    $turnAI.Schemas=$schemas
    $failures.Clear()
    $turnAI.Validate($listener)
    $baseline=$failures.ToArray()
    foreach($item in $turnDiff.diff.add){
        $points=$turnAI.SelectNodes($item.sel)
        if($points.Count -ne 1 -or $item.pos -ne 'before'){throw 'Ambiguous alignment selector'}
        if($item.SelectSingleNode('.//move_to|.//wait|.//run_script|.//get_attackstrength|.//apply_damage')){throw 'Unsafe alignment hook'}
        $point=$points[0]
        foreach($action in $item.ChildNodes){[void]$point.ParentNode.InsertBefore($turnAI.ImportNode($action,$true),$point)}
    }
    $failures.Clear()
    $turnAI.Validate($listener)
    if(($baseline -join '|') -cne ($failures -join '|')){throw "Alignment changed XSD diagnostics: $failures"}
}
'Validated native capital alignment in both script stacks.'

# Verify the supply branch in the actual stock script, including the
# unchanged order definition, resume labels and interrupt placement.
[xml]$supply=Get-Content (Join-Path $Libraries '../aiscripts/order.supply.xml') -Raw
[xml]$rear=Get-Content 'fleet_doctrine/aiscripts/order.supply.xml' -Raw
$supply.Schemas=$schemas
$failures.Clear()
$supply.Validate($listener)
$beforeRear=@($failures)
$definition=$supply.aiscript.order.OuterXml
foreach($op in $rear.diff.add){
    $matchesRear=$supply.SelectNodes($op.sel)
    if($matchesRear.Count -ne 1){throw "Ambiguous supply selector $($op.sel)"}
    $node=$matchesRear[0]
    foreach($child in $op.ChildNodes){
        $item=$supply.ImportNode($child,$true)
        if($op.pos -eq 'before'){[void]$node.ParentNode.InsertBefore($item,$node)}
        else{[void]$node.AppendChild($item)}
    }
}
$op=$rear.diff.replace
$points=$supply.SelectNodes($op.sel)
if($points.Count -ne 1){throw 'Ambiguous supply trade toggle'}
$point=$points[0]
foreach($child in $op.ChildNodes){[void]$point.ParentNode.InsertBefore($supply.ImportNode($child,$true),$point)}
[void]$point.ParentNode.RemoveChild($point)
$failures.Clear()
$supply.Validate($listener)
if(($beforeRear -join '|') -cne ($failures -join '|') -or $definition -cne $supply.aiscript.order.OuterXml){throw "Supply order or schema changed: $failures"}
'Validated Rear Echelon selectors, merged supply AI and unchanged default order.'
