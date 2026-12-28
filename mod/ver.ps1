# Folhas de contato rapidas, sem abrir o jogo.  Ex.: .\ver.ps1 butterfly:steel:inspect:0/5/16
# Compila so as classes que nao dependem do Minecraft.
$m = $PSScriptRoot; $raiz = Split-Path $m; $f = "$raiz\ferramentas"; $o = "$m\build\viewer"; $c = "$f\gradle-home\caches\modules-2\files-2.1"
$lib = Get-ChildItem $c -Recurse -Include 'lwjgl-2.9.4-nightly-20150209.jar','lwjgl_util-2.9.4-nightly-20150209.jar','gson-2.2.4.jar' | Select-Object -Expand FullName
$cp = (@($lib) + $o) -join ';'
if (-not (Test-Path "$o\natives\lwjgl64.dll")) {
    New-Item -ItemType Directory -Force "$o\natives" | Out-Null
    $n = (Get-ChildItem "$c\org.lwjgl.lwjgl" -Recurse -Filter '*natives-windows.jar' | Select-Object -First 1).FullName
    tar.exe -xf $n -C "$o\natives"
}
$src = Get-ChildItem "$m\src\main\java\com\kawan\butterflyknife\core\*.java", "$m\src\dev\java\com\kawan\butterflyknife\dev\Viewer.java" | ForEach-Object { '"' + $_.FullName.Replace('\','/') + '"' }
[IO.File]::WriteAllLines("$o\src.txt", [string[]]$src)
& "$f\jdk8\bin\javac.exe" -nowarn -encoding UTF-8 -d $o -cp $cp "@$o\src.txt"; if ($LASTEXITCODE) { exit 1 }
$skin = if ($env:VER_SKIN) { $env:VER_SKIN } else { "$raiz\arte\skin_teste.png" }
$out = if ($env:VER_SAIDA) { $env:VER_SAIDA } else { "$raiz\revisao" }
& "$f\jdk8\bin\java.exe" "-Djava.library.path=$o\natives" -cp $cp com.kawan.butterflyknife.dev.Viewer "$m\src\main\resources\assets\butterflyknife" $skin $out @args
exit $LASTEXITCODE
