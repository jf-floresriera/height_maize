@echo off
rem ===========================================================================
rem  Fotogrametria con OpenDroneMap NATIVO en Windows (sin Docker, sin admin).
rem  1) Instalar ODM: https://github.com/OpenDroneMap/ODM/releases  (ODM_Setup_x.y.z.exe)
rem     Instalacion silenciosa por usuario:
rem       ODM_Setup_3.6.2.exe /VERYSILENT /CURRENTUSER /DIR=E:\ODM
rem  2) Copiar SOLO las fotos RGB (*_D.JPG) a  <PROYECTO>\images
rem  3) Ejecutar:  run_odm_windows.bat E:\ODM E:\odm_projects\sept_047
rem  Salidas: <PROYECTO>\odm_dem\dsm.tif, dtm.tif, odm_orthophoto\odm_orthophoto.tif,
rem           odm_georeferencing\odm_georeferenced_model.laz
rem ===========================================================================
setlocal
set ODM_DIR=%~1
set PROJECT=%~2
if "%ODM_DIR%"=="" set ODM_DIR=E:\ODM
if "%PROJECT%"=="" (echo Uso: run_odm_windows.bat ODM_DIR PROYECTO & exit /b 1)

rem Algunas consolas desactivan buscar .bat en la carpeta actual; ODM lo necesita
set NoDefaultCurrentDirectoryInExePath=
set ODMDONTSETPYCACHE=1
cd /d "%ODM_DIR%"

rem Parametros para altura de cultivo:
rem   --pc-quality high / --feature-quality high : nube densa fina (hojas de maiz)
rem   --dem-resolution 2.5  (cm)  MDS fino; --orthophoto-resolution 1.5 (cm)
rem   --dsm --dtm           : genera MDS y MDT (SMRF) + nube clasificada
rem   La altitud se toma del EXIF (RTK, elipsoidal), igual que el vuelo de mayo en Metashape.
call "%ODM_DIR%\winrun.bat" "%PROJECT%" ^
  --dsm --dtm ^
  --pc-quality high --feature-quality high ^
  --dem-resolution 2.5 --orthophoto-resolution 1.5 ^
  --smrf-threshold 0.25 --smrf-window 15 ^
  --max-concurrency %NUMBER_OF_PROCESSORS%
endlocal
