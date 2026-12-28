# Uso: .\g.ps1 <tarefas do gradle>   (usa o JDK e o Gradle portateis de ..\ferramentas)
$f = Join-Path (Split-Path $PSScriptRoot) 'ferramentas'
$env:JAVA_HOME = "$f\jdk17"; $env:GRADLE_USER_HOME = "$f\gradle-home"
& "$f\gradle\bin\gradle.bat" -p $PSScriptRoot --console=plain @args
exit $LASTEXITCODE
