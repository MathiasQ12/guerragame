#include "GGMenu.h"
#include "GGObjetos.h"
#include "GGSoldado.h"
#include "AudioDevice.h"
#include "Camera/CameraActor.h"
#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Styling/CoreStyle.h"

const FGGDificultad UGGPartida::Dificultades[4] = {
	{TEXT("RECLUTA"), TEXT("Enemigos lentos y con mala puntería"), 5, 1.1f, 2.8f, 2, 4, 4, .15f}, {TEXT("SOLDADO"), TEXT("Combate equilibrado"), 9, .65f, 1.7f, 3, 5, 4, .35f},
	{TEXT("VETERANO"), TEXT("Reaccionan rápido y aciertan más"), 13, .42f, 1.25f, 4, 6, 4, .5f}, {TEXT("PESADILLA"), TEXT("Superioridad enemiga y casi sin fallos"), 19, .25f, .85f, 6, 7, 4, .65f}};
const FGGBando UGGPartida::Bandos[2] = {
	{TEXT("ALIANZA DEL NORTE"), TEXT("Ejército regular. Uniforme de campaña verde."), FLinearColor(.22f, .55f, .95f), FLinearColor(1, 1, 1)},
	{TEXT("LEGIÓN ROJA"), TEXT("Fuerza rebelde. Uniforme de tierra rojiza."), FLinearColor(.92f, .18f, .12f), FLinearColor(.80f, .42f, .34f)}};
const FGGMapa UGGPartida::Mapas[4] = {
	{TEXT("Desierto"), TEXT("ALDEA DEL DESIERTO"), TEXT("Casas de piedra y callejones")}, {TEXT("Ciudad"), TEXT("CIUDAD EN RUINAS"), TEXT("Calles, edificios y escombros")},
	{TEXT("Nieve"), TEXT("BASE NEVADA"), TEXT("Contenedores y hangares")}, {TEXT("Juego"), TEXT("CAMPO DE PRÁCTICAS"), TEXT("Sin límite, tú solo contra ocho")}};

UGGPartida* UGGPartida::De(const UObject* O) { const UWorld* W = O ? O->GetWorld() : nullptr; return W ? Cast<UGGPartida>(W->GetGameInstance()) : nullptr; }
void UGGPartida::Init()
{
	Super::Init(); Bando = FMath::Clamp(Bando, 0, 1); Mapa = FMath::Clamp(Mapa, 0, 3); Dificultad = FMath::Clamp(Dificultad, 0, 3);
	if (FString(FCommandLine::Get()).Contains(TEXT("-GG"))) { Dificultad = 1; Bando = 0; bMujer = bPrimera = bInvertirY = false; Sensibilidad = 10; }      // las pruebas no dependen de lo guardado
	FParse::Value(FCommandLine::Get(), TEXT("GGDificultad="), Dificultad); FParse::Value(FCommandLine::Get(), TEXT("GGBando="), Bando); Dificultad = FMath::Clamp(Dificultad, 0, 3); Bando = FMath::Clamp(Bando, 0, 1);
}
void UGGPartida::Aplica()
{
	if (GEngine) if (FAudioDeviceHandle A = GEngine->GetMainAudioDevice()) A->SetTransientPrimaryVolume(Volumen/10.f);
	if (UGameUserSettings* U = GEngine ? GEngine->GetGameUserSettings() : nullptr) if (U->GetOverallScalabilityLevel() != Calidad) { U->SetOverallScalabilityLevel(Calidad); U->ApplyNonResolutionSettings(); }
}
void UGGPartida::Guarda() { if (!FString(FCommandLine::Get()).Contains(TEXT("-GG"))) SaveConfig(); }

// ---------------------------------------------------------------- control
void AGGControl::BeginPlay() { Super::BeginPlay(); if (IsLocalController()) { SetInputMode(FInputModeGameOnly()); bShowMouseCursor = false; }      // el modo del menu sobrevive al cambio de mapa y dejaria el raton sin capturar
	if (UGGPartida* P = UGGPartida::De(this)) if (!FString(FCommandLine::Get()).Contains(TEXT("-GG"))) P->Aplica(); }
bool AGGControl::InputKey(const FInputKeyEventArgs& P)
{
	if (P.Event != IE_Released && P.Event != IE_Axis) if (AGGMarcador* M = Cast<AGGMarcador>(MyHUD)) if (M->Tecla(P.Key, P.Event == IE_Pressed || P.Event == IE_DoubleClick)) return true;
	return Super::InputKey(P);
}

// ---------------------------------------------------------------- piezas del menu
static FSlateFontInfo Letra(float Tam, bool bNegrita) { return FCoreStyle::GetDefaultFontStyle(bNegrita ? "Bold" : "Regular", FMath::Max(6, FMath::RoundToInt(Tam))); }
static const FLinearColor Blanco(.95f, .95f, .93f), Gris(.62f, .63f, .62f), Naranja(.93f, .55f, .12f), Fondo(.015f, .018f, .02f, .82f);
FVector2D AGGMarcador::Mide(const FString& T, float Tam, bool bN) const { return FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer() ? FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, Letra(Tam*K*.75f, bN))) : FVector2D(T.Len()*Tam*K*.5f, Tam*K); }
void AGGMarcador::Txt(const FString& T, float X, float Y, float Tam, FLinearColor C, int32 Al, bool bN, bool bSombra)
{
	if (!Fuente) Fuente = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto")); if (!Fuente) return;      // el lienzo exige una fuente de tipo Runtime aunque se use la de Slate
	const float DX = Al ? Mide(T, Tam, bN).X*(Al == 1 ? .5f : 1.f) : 0; FCanvasTextItem I(FVector2D(FMath::RoundToFloat(X-DX), FMath::RoundToFloat(Y)), FText::FromString(T), Fuente, C); I.SlateFontInfo = Letra(Tam*K*.75f, bN); I.BlendMode = SE_BLEND_Translucent;
	if (bSombra) I.EnableShadow(FLinearColor(0, 0, 0, .75f*C.A), FVector2D(FMath::Max(1.f, 1.5f*K))); Canvas->DrawItem(I);
}
bool AGGMarcador::Zona(float X, float Y, float An, float Al, bool& bEncima)
{
	const int32 Yo = Orden++; const bool bDentro = Raton.X >= X && Raton.X < X+An && Raton.Y >= Y && Raton.Y < Y+Al; if (bDentro && !Raton.Equals(RatonAntes, .5f)) Foco = Yo; bEncima = Foco == Yo;
	if ((bDentro && bClic) || (bEncima && bEntrar)) { bClic = bEntrar = false; Foco = Yo; return true; } return false;
}
bool AGGMarcador::Boton(const FString& T, float X, float Y, float An, float Al, bool bElegido, FLinearColor Color, float Tam, int32 Alinea)
{
	bool bEncima; const bool R = Zona(X, Y, An, Al, bEncima); DrawRect(bElegido ? FLinearColor(Color.R*.75f, Color.G*.75f, Color.B*.75f, .95f) : bEncima ? FLinearColor(.16f, .17f, .18f, .95f) : FLinearColor(.05f, .055f, .06f, .85f), X, Y, An, Al);
	if (bEncima) { const float G = FMath::Max(2.f, 3*K); DrawRect(Color, X, Y, G, Al); DrawRect(Color, X, Y+Al-G*.5f, An, G*.5f); }
	const FVector2D M = Mide(T, Tam, true); Txt(T, Alinea == 1 ? X+An/2 : X+22*K, Y+(Al-M.Y)/2, Tam, bElegido || bEncima ? FLinearColor::White : FLinearColor(.8f, .8f, .78f), Alinea == 1 ? 1 : 0, true, false); return R;
}
void AGGMarcador::Abre(EGGPantalla P)
{
	Pantalla = P; Foco = 0; bClic = bEntrar = false; APlayerController* PC = GetOwningPlayerController(); if (!PC) return; const bool M = EnMenu(); AGGModo* J = GetWorld()->GetAuthGameMode<AGGModo>();
	PC->bShowMouseCursor = M; if (M) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)); else PC->SetInputMode(FInputModeGameOnly()); PC->FlushPressedKeys(); if (J && !J->bMenu) PC->SetPause(M);
	UE_LOG(LogTemp, Warning, TEXT("GG PANTALLA %d"), int32(P));
}
bool AGGMarcador::Tecla(FKey T, bool bP)
{
	if (!EnMenu()) { if (bP && (T == EKeys::Escape || T == EKeys::P)) { Abre(EGGPantalla::Pausa); return true; } return false; }
	if (T == EKeys::LeftMouseButton) { if (bP) bClic = true; } else if (T == EKeys::Enter || T == EKeys::SpaceBar) { if (bP) bEntrar = true; } else if (T == EKeys::Up || T == EKeys::W || T == EKeys::Left || T == EKeys::A) Mover = -1; else if (T == EKeys::Down || T == EKeys::S || T == EKeys::Right || T == EKeys::D || T == EKeys::Tab) Mover = 1;
	else if (T == EKeys::Escape && bP) { if (Pantalla == EGGPantalla::Pausa) Abre(EGGPantalla::Nada); else if (Pantalla == EGGPantalla::Partida) Abre(EGGPantalla::Inicio); else if (Pantalla == EGGPantalla::Controles || Pantalla == EGGPantalla::Ajustes) { if (UGGPartida* P = UGGPartida::De(this)) P->Guarda(); Abre(Vuelve); } }
	return T != EKeys::F11 && T != EKeys::Tilde;
}
void AGGMarcador::Viaja(FName M) { Destino = M; Cargando = 0; if (UGGPartida* P = UGGPartida::De(this)) P->Guarda(); }

void AGGMarcador::DrawHUD()
{
	Super::DrawHUD(); if (!Canvas) return; W = Canvas->SizeX; H = Canvas->SizeY; K = FMath::Min(H/1080, W/1920); APlayerController* PC = GetOwningPlayerController(); const AGGModo* J = GetWorld()->GetAuthGameMode<AGGModo>();
	static const bool bFoto = FParse::Param(FCommandLine::Get(), TEXT("GGFoto")); if (bFoto) { for (TActorIterator<ACameraActor> I(GetWorld()); I; ++I) if (PC && I->GetActorLabel() == TEXT("Foto")) PC->SetViewTarget(*I); return; }
	static const bool bPrueba = FParse::Param(FCommandLine::Get(), TEXT("GGPruebaMenu")); if (bPrueba) PruebaMenu();
	if (Cargando >= 0)
	{
		DrawRect(FLinearColor(.01f, .012f, .014f), 0, 0, W, H); Txt(TEXT("CARGANDO..."), W/2, H/2-30*K, 40, Blanco, 1, true); if (++Cargando == 3) { if (PC) PC->SetPause(false); UGameplayStatics::OpenLevel(this, Destino); } return;
	}
	if (J && J->bMenu && !EnMenu()) Abre(EGGPantalla::Inicio); if (J && J->bFin && !EnMenu()) Abre(EGGPantalla::Fin);
	if (!EnMenu()) { if (const AGGSoldado* S = Cast<AGGSoldado>(GetOwningPawn())) Juego(S); return; }
	RatonAntes = Raton; float MX, MY; if (RatonPrueba.X >= 0) Raton = RatonPrueba*FVector2D(W, H); else if (PC && PC->GetMousePosition(MX, MY)) Raton = FVector2D(MX, MY);
	Orden = 0;
	switch (Pantalla) { case EGGPantalla::Inicio: PInicio(); break; case EGGPantalla::Partida: PPartida(); break; case EGGPantalla::Controles: PControles(); break; case EGGPantalla::Ajustes: PAjustes(); break; case EGGPantalla::Pausa: PPausa(); break; case EGGPantalla::Fin: PFin(); break; default: break; }
	if (Orden) Foco = (Foco+Mover+Orden)%Orden; Mover = 0; bClic = bEntrar = false;
}

// ---------------------------------------------------------------- pantallas
void AGGMarcador::PInicio()
{
	DrawRect(FLinearColor(.01f, .012f, .014f, .78f), 0, 0, 640*K, H); DrawRect(Naranja, 640*K, 0, 3*K, H);
	Txt(TEXT("GUERRAGAME"), 80*K, 150*K, 72, Blanco, 0, true); DrawRect(Naranja, 84*K, 262*K, 120*K, 5*K); Txt(TEXT("Dos bandos. Un solo campo de batalla."), 84*K, 285*K, 21, Gris);
	const float X = 80*K, A = 460*K, L = 68*K; float Y = 420*K;
	if (Boton(TEXT("JUGAR"), X, Y, A, L, false, Naranja, 26, 0)) { Abre(EGGPantalla::Partida); return; } Y += 82*K;
	if (Boton(TEXT("CONTROLES"), X, Y, A, L, false, Naranja, 26, 0)) { Vuelve = EGGPantalla::Inicio; Abre(EGGPantalla::Controles); return; } Y += 82*K;
	if (Boton(TEXT("AJUSTES"), X, Y, A, L, false, Naranja, 26, 0)) { Vuelve = EGGPantalla::Inicio; Abre(EGGPantalla::Ajustes); return; } Y += 82*K;
	if (Boton(TEXT("SALIR"), X, Y, A, L, false, Naranja, 26, 0)) UKismetSystemLibrary::QuitGame(this, GetOwningPlayerController(), EQuitPreference::Quit, false);
	Txt(TEXT("Ratón o flechas + Enter"), 84*K, H-70*K, 17, Gris);
}
void AGGMarcador::PPartida()
{
	UGGPartida* P = UGGPartida::De(this); if (!P) return; if (!Fotos.Num()) for (const FGGMapa& M : UGGPartida::Mapas) Fotos.Add(LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Interfaz/T_%s.T_%s"), M.Archivo, M.Archivo), nullptr, LOAD_NoWarn | LOAD_Quiet));
	DrawRect(FLinearColor(.01f, .012f, .014f, .80f), 0, 0, W, H); const float X0 = W/2-840*K, An = 1680*K; float Y = 55*K; Txt(TEXT("PREPARAR PARTIDA"), X0, Y, 44, Blanco, 0, true);
	Y = 145*K; Txt(TEXT("MAPA"), X0, Y, 20, Naranja, 0, true); Y += 36*K; const float AM = (An-3*20*K)/4, LM = AM*9/16;
	for (int32 i = 0; i < 4; i++)
	{
		const float X = X0+i*(AM+20*K); bool bE; const bool bS = P->Mapa == i; if (Zona(X, Y, AM, LM+78*K, bE)) P->Mapa = i; const float G = (bS ? 5 : bE ? 3 : 0)*K; if (G > 0) DrawRect(bS ? Naranja : Gris, X-G, Y-G, AM+2*G, LM+78*K+2*G);
		DrawRect(FLinearColor(.03f, .033f, .036f), X, Y, AM, LM+78*K); if (Fotos[i]) { FCanvasTileItem T(FVector2D(X, Y), Fotos[i]->GetResource(), FVector2D(AM, LM), bS || bE ? FLinearColor::White : FLinearColor(.55f, .55f, .55f)); T.BlendMode = SE_BLEND_Opaque; Canvas->DrawItem(T); }
		Txt(UGGPartida::Mapas[i].Nombre, X+16*K, Y+LM+12*K, 20, Blanco, 0, true); Txt(UGGPartida::Mapas[i].Nota, X+16*K, Y+LM+42*K, 16, Gris);
	}
	Y += LM+118*K; Txt(TEXT("DIFICULTAD"), X0, Y, 20, Naranja, 0, true); Y += 36*K; for (int32 i = 0; i < 4; i++) if (Boton(UGGPartida::Dificultades[i].Nombre, X0+i*(AM+20*K), Y, AM, 58*K, P->Dificultad == i, Naranja, 22)) P->Dificultad = i;
	Txt(P->Mapa == 3 ? FString(P->D().Nota) : FString::Printf(TEXT("%s  -  %d contra %d"), P->D().Nota, P->D().Aliados+1, P->D().Enemigos), X0, Y+68*K, 18, Gris);
	Y += 118*K; Txt(TEXT("BANDO"), X0, Y, 20, Naranja, 0, true); Txt(TEXT("SOLDADO"), X0+2*(AM+20*K), Y, 20, Naranja, 0, true); Txt(TEXT("VISTA"), X0+3*(AM+20*K), Y, 20, Naranja, 0, true); Y += 36*K;
	for (int32 i = 0; i < 2; i++)
	{
		const FGGBando& B = UGGPartida::Bandos[i]; const float X = X0+i*(AM+20*K); bool bE; if (Zona(X, Y, AM, 126*K, bE)) P->Bando = i; const bool bS = P->Bando == i; const float G = (bS ? 4 : bE ? 2 : 0)*K; if (G > 0) DrawRect(bS ? B.Color : Gris, X-G, Y-G, AM+2*G, 126*K+2*G);
		DrawRect(bS ? FLinearColor(B.Color.R*.28f, B.Color.G*.28f, B.Color.B*.28f) : FLinearColor(.03f, .033f, .036f), X, Y, AM, 126*K); DrawRect(B.Color, X, Y, 10*K, 126*K); Txt(B.Nombre, X+30*K, Y+26*K, 23, Blanco, 0, true); Txt(B.Nota, X+30*K, Y+68*K, 15, Gris);
	}
	const FLinearColor CB = UGGPartida::Bandos[P->Bando].Color; float X = X0+2*(AM+20*K); if (Boton(TEXT("HOMBRE"), X, Y, AM, 58*K, !P->bMujer, CB)) P->bMujer = false; if (Boton(TEXT("MUJER"), X, Y+68*K, AM, 58*K, P->bMujer, CB)) P->bMujer = true;
	X += AM+20*K; if (Boton(TEXT("TERCERA PERSONA"), X, Y, AM, 58*K, !P->bPrimera, CB)) P->bPrimera = false; if (Boton(TEXT("PRIMERA PERSONA"), X, Y+68*K, AM, 58*K, P->bPrimera, CB)) P->bPrimera = true;
	Y = FMath::Max(Y+170*K, H-120*K); if (Boton(TEXT("VOLVER"), X0, Y, 260*K, 70*K, false, Naranja, 22)) { Abre(EGGPantalla::Inicio); return; } if (Boton(TEXT("EMPEZAR"), X0+An-420*K, Y, 420*K, 70*K, true, Naranja, 28)) Viaja(FName(*FString::Printf(TEXT("/Game/Mapas/%s"), UGGPartida::Mapas[P->Mapa].Archivo)));
}
void AGGMarcador::PControles()
{
	DrawRect(FLinearColor(.01f, .012f, .014f, .84f), 0, 0, W, H); const float X = W/2-480*K; float Y = 90*K; Txt(TEXT("CONTROLES"), X, Y, 44, Blanco, 0, true); Y += 100*K;
	const TCHAR* F[][2] = {{TEXT("W A S D"), TEXT("Moverse")}, {TEXT("Ratón"), TEXT("Mirar")}, {TEXT("Shift"), TEXT("Correr")}, {TEXT("Espacio"), TEXT("Saltar")}, {TEXT("C"), TEXT("Agacharse")}, {TEXT("Clic izquierdo"), TEXT("Disparar")}, {TEXT("Clic derecho"), TEXT("Apuntar")}, {TEXT("R"), TEXT("Recargar")}, {TEXT("G"), TEXT("Lanzar granada")}, {TEXT("V"), TEXT("Primera / tercera persona")}, {TEXT("Q"), TEXT("Cambiar de soldado")}, {TEXT("Tab"), TEXT("Ver la puntuación")}, {TEXT("Esc o P"), TEXT("Pausa")}};
	for (auto& L : F) { DrawRect(Fondo, X, Y, 960*K, 48*K); Txt(L[0], X+24*K, Y+10*K, 21, Naranja, 0, true); Txt(L[1], X+400*K, Y+10*K, 21, Blanco); Y += 54*K; }
	if (Boton(TEXT("VOLVER"), X, Y+24*K, 260*K, 64*K, false, Naranja, 22)) Abre(Vuelve);
}
void AGGMarcador::PAjustes()
{
	UGGPartida* P = UGGPartida::De(this); if (!P) return; DrawRect(FLinearColor(.01f, .012f, .014f, .84f), 0, 0, W, H); const float X = W/2-480*K; float Y = 150*K; Txt(TEXT("AJUSTES"), X, Y, 44, Blanco, 0, true); Y += 120*K; bool bCambio = false;
	auto Fila = [&](const TCHAR* N, const FString& V, int32& Valor, int32 Min, int32 Max) { DrawRect(Fondo, X, Y, 960*K, 66*K); Txt(N, X+24*K, Y+18*K, 23, Blanco); if (Boton(TEXT("-"), X+560*K, Y+6*K, 70*K, 54*K, false, Naranja, 26)) { Valor = FMath::Max(Min, Valor-1); bCambio = true; } Txt(V, X+760*K, Y+18*K, 23, Blanco, 1, true); if (Boton(TEXT("+"), X+880*K, Y+6*K, 70*K, 54*K, false, Naranja, 26)) { Valor = FMath::Min(Max, Valor+1); bCambio = true; } Y += 78*K; };
	Fila(TEXT("Sensibilidad del ratón"), FString::Printf(TEXT("%.1f"), P->Sensibilidad/10.f), P->Sensibilidad, 1, 40); Fila(TEXT("Volumen"), FString::Printf(TEXT("%d %%"), P->Volumen*10), P->Volumen, 0, 10);
	const TCHAR* Q[] = {TEXT("Baja"), TEXT("Media"), TEXT("Alta"), TEXT("Épica")}; Fila(TEXT("Calidad gráfica"), Q[FMath::Clamp(P->Calidad, 0, 3)], P->Calidad, 0, 3);
	DrawRect(Fondo, X, Y, 960*K, 66*K); Txt(TEXT("Invertir eje vertical"), X+24*K, Y+18*K, 23, Blanco); if (Boton(P->bInvertirY ? TEXT("SÍ") : TEXT("NO"), X+560*K, Y+6*K, 390*K, 54*K, P->bInvertirY)) P->bInvertirY = !P->bInvertirY; Y += 78*K;
	UGameUserSettings* U = GEngine->GetGameUserSettings(); const bool bC = U && U->GetFullscreenMode() != EWindowMode::Windowed; DrawRect(Fondo, X, Y, 960*K, 66*K); Txt(TEXT("Pantalla completa"), X+24*K, Y+18*K, 23, Blanco);
	if (Boton(bC ? TEXT("SÍ") : TEXT("NO"), X+560*K, Y+6*K, 390*K, 54*K, bC) && U) { U->SetFullscreenMode(bC ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen); U->SetScreenResolution(bC ? FIntPoint(1600, 900) : U->GetDesktopResolution()); U->ApplyResolutionSettings(false); U->SaveSettings(); } Y += 78*K;
	if (bCambio) P->Aplica(); if (Boton(TEXT("VOLVER"), X, Y+30*K, 260*K, 64*K, false, Naranja, 22)) { P->Guarda(); Abre(Vuelve); }
}
void AGGMarcador::Tabla(float Y)
{	// los dos bandos con bajas y muertes
	const AGGModo* J = GetWorld()->GetAuthGameMode<AGGModo>(); if (!J) return;
	for (int32 B = 0; B < 2; B++)
	{
		const float X = W/2+(B ? 15 : -615)*K, A = 600*K; const FGGBando& D = UGGPartida::Bandos[B]; DrawRect(FLinearColor(D.Color.R*.4f, D.Color.G*.4f, D.Color.B*.4f, .95f), X, Y, A, 52*K); Txt(D.Nombre, X+18*K, Y+12*K, 22, Blanco, 0, true); Txt(FString::FromInt(J->Puntos[B]), X+A-20*K, Y+8*K, 28, Blanco, 2, true);
		TArray<const AGGSoldado*> L; for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (I->Bando == B) L.Add(*I); L.Sort([](const AGGSoldado& P, const AGGSoldado& Q) { return P.Bajas > Q.Bajas; }); float Z = Y+56*K; Txt(TEXT("BAJAS"), X+A-130*K, Z+4*K, 14, Gris, 2); Txt(TEXT("MUERTES"), X+A-20*K, Z+4*K, 14, Gris, 2); Z += 28*K;
		for (const AGGSoldado* S : L) { const bool bYo = S->IsPlayerControlled(); DrawRect(bYo ? FLinearColor(.25f, .16f, .05f, .9f) : Fondo, X, Z, A, 38*K); Txt(S->Nombre, X+18*K, Z+7*K, 19, S->Muerto() ? Gris : Blanco, 0, bYo); Txt(FString::FromInt(S->Bajas), X+A-130*K, Z+7*K, 19, Blanco, 2); Txt(FString::FromInt(S->Muertes), X+A-20*K, Z+7*K, 19, Blanco, 2); Z += 41*K; }
	}
}
void AGGMarcador::PPausa()
{
	DrawRect(FLinearColor(.01f, .012f, .014f, .72f), 0, 0, W, H); Txt(TEXT("PAUSA"), W/2, 90*K, 54, Blanco, 1, true); Tabla(200*K); const float X = W/2-230*K, A = 460*K, L = 60*K; float Y = H-380*K;
	if (Boton(TEXT("CONTINUAR"), X, Y, A, L, false, Naranja, 23)) { Abre(EGGPantalla::Nada); return; } Y += 70*K; if (Boton(TEXT("CONTROLES"), X, Y, A, L, false, Naranja, 23)) { Vuelve = EGGPantalla::Pausa; Abre(EGGPantalla::Controles); return; } Y += 70*K;
	if (Boton(TEXT("AJUSTES"), X, Y, A, L, false, Naranja, 23)) { Vuelve = EGGPantalla::Pausa; Abre(EGGPantalla::Ajustes); return; } Y += 70*K; if (Boton(TEXT("SALIR AL MENÚ"), X, Y, A, L, false, Naranja, 23)) Viaja("/Game/Mapas/Menu");
}
void AGGMarcador::PFin()
{
	const AGGModo* J = GetWorld()->GetAuthGameMode<AGGModo>(); const UGGPartida* P = UGGPartida::De(this); if (!J || !P) return; const int32 M = J->Puntos[P->Bando], E = J->Puntos[1-P->Bando]; DrawRect(FLinearColor(.01f, .012f, .014f, .78f), 0, 0, W, H);
	Txt(M > E ? TEXT("VICTORIA") : M < E ? TEXT("DERROTA") : TEXT("EMPATE"), W/2, 90*K, 84, M > E ? FLinearColor(.45f, .85f, .35f) : M < E ? FLinearColor(.9f, .2f, .14f) : Blanco, 1, true); Txt(FString::Printf(TEXT("%d  -  %d"), M, E), W/2, 205*K, 40, Blanco, 1, true); Tabla(300*K);
	const float Y = H-170*K; if (Boton(TEXT("JUGAR OTRA VEZ"), W/2-440*K, Y, 420*K, 70*K, true, Naranja, 24)) Viaja(FName(*UGameplayStatics::GetCurrentLevelName(this))); if (Boton(TEXT("MENÚ PRINCIPAL"), W/2+20*K, Y, 420*K, 70*K, false, Naranja, 24)) Viaja("/Game/Mapas/Menu");
}

// ---------------------------------------------------------------- marcador durante el juego
void AGGMarcador::Juego(const AGGSoldado* S)
{
	const AGGModo* J = GetWorld()->GetAuthGameMode<AGGModo>(); const float CX = W/2, CY = H/2; const FLinearColor B(1, 1, 1, .9f); APlayerController* PC = GetOwningPlayerController();
	if (S->Herido > 0)
	{	// borde rojo y marca hacia el lado del que viene el dano
		for (int32 i = 0; i < 10; i++) { const float E = 12*K, D = i*E; const FLinearColor C(.6f, 0, 0, S->Herido*.45f*FMath::Square(1-i/10.f)); DrawRect(C, D, D, W-2*D, E); DrawRect(C, D, H-D-E, W-2*D, E); DrawRect(C, D, D+E, E, H-2*D-2*E); DrawRect(C, W-D-E, D+E, E, H-2*D-2*E); }
		const FVector De = S->HeridoDe-S->GetActorLocation(); if (De.Size2D() > 30) { const float An = FMath::DegreesToRadians(De.Rotation().Yaw-S->GetControlRotation().Yaw); for (int32 i = -5; i < 5; i++) { const float A0 = An+i*.05f, A1 = A0+.05f, Ra = 190*K; DrawLine(CX+FMath::Sin(A0)*Ra, CY-FMath::Cos(A0)*Ra, CX+FMath::Sin(A1)*Ra, CY-FMath::Cos(A1)*Ra, FLinearColor(1, .1f, .05f, S->Herido), 7*K); } }
	}
	bool bAmigo = false;
	for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (*I != S && I->Bando == S->Bando && !I->Muerto())
	{	// companeros: nombre y barra sobre la cabeza
		const FVector P = Project(I->GetActorLocation()+FVector(0, 0, 118), false); if (P.Z <= 0) continue; const FLinearColor C = UGGPartida::Bandos[I->Bando].Color; const float D = S->GetDistanceTo(*I); Txt(I->Nombre, P.X, P.Y-24*K, D < 1500 ? 16 : 13, FLinearColor(FMath::Lerp(C.R, 1.f, .5f), FMath::Lerp(C.G, 1.f, .5f), FMath::Lerp(C.B, 1.f, .5f)), 1, true); DrawRect(FLinearColor(0, 0, 0, .5f), P.X-26*K, P.Y, 52*K, 5*K); DrawRect(C, P.X-26*K, P.Y, 52*K*I->Vida/I->VidaMax, 5*K);
		const FVector Q = Project(I->GetActorLocation()+FVector(0, 0, 30), false); if (Q.Z > 0 && FVector2D(Q.X-CX, Q.Y-CY).Size() < 26000*K/FMath::Max(D, 100.f)) bAmigo = true;
	}
	if (J && J->bEquipos)
	{	// puntuacion y reloj
		const int32 M = S->Bando, E = 1-M; const FLinearColor CM = UGGPartida::Bandos[M].Color, CE = UGGPartida::Bandos[E].Color; const float Y = 24*K; DrawRect(Fondo, CX-230*K, Y, 460*K, 62*K); DrawRect(CM, CX-230*K, Y, 6*K, 62*K); DrawRect(CE, CX+224*K, Y, 6*K, 62*K);
		Txt(FString::FromInt(J->Puntos[M]), CX-150*K, Y+8*K, 36, Blanco, 1, true); Txt(FString::FromInt(J->Puntos[E]), CX+150*K, Y+8*K, 36, Blanco, 1, true); const int32 T = FMath::Max(0, FMath::CeilToInt(J->Tiempo)); Txt(FString::Printf(TEXT("%d:%02d"), T/60, T%60), CX, Y+7*K, 24, T < 30 ? Naranja : Blanco, 1, true); Txt(FString::Printf(TEXT("A %d BAJAS"), J->Meta), CX, Y+38*K, 13, Gris, 1);
		DrawRect(CM, CX-224*K, Y+58*K, 224*K*FMath::Min(1.f, float(J->Puntos[M])/J->Meta), 4*K); const float LE = 224*K*FMath::Min(1.f, float(J->Puntos[E])/J->Meta); DrawRect(CE, CX+224*K-LE, Y+58*K, LE, 4*K);
	}
	if (J) { float Y = 40*K; for (const FGGAviso& A : J->Avisos) { const float R = GetWorld()->GetTimeSeconds()-A.T; if (R > 5) continue; const float Al = FMath::Clamp(5-R, 0.f, 1.f); FLinearColor C1 = UGGPartida::Bandos[A.De].Color, C2 = UGGPartida::Bandos[A.Victima].Color; C1 = FMath::Lerp(C1, FLinearColor::White, .35f); C2 = FMath::Lerp(C2, FLinearColor::White, .35f); C1.A = C2.A = Al; const float X2 = W-50*K, A2 = Mide(A.Muerto, 18, true).X; Txt(A.Muerto, X2, Y, 18, C2, 2, true); Txt(A.Arma, X2-A2-14*K, Y+2*K, 15, FLinearColor(.85f, .85f, .85f, Al), 2); Txt(A.Autor, X2-A2-28*K-Mide(A.Arma, 15, false).X, Y, 18, C1, 2, true); Y += 30*K; } }
	if (PC && PC->IsInputKeyDown(EKeys::Tab)) { Tabla(200*K); return; }
	if (S->Muerto()) { Txt(TEXT("HAS CAÍDO"), CX, CY-90*K, 60, FLinearColor(.9f, .15f, .1f), 1, true); if (!S->UltimoAgresor.IsEmpty()) Txt(TEXT("Te eliminó ")+S->UltimoAgresor, CX, CY-10*K, 24, Blanco, 1); Txt(TEXT("Volviendo al combate..."), CX, CY+30*K, 20, Gris, 1); return; }
	for (TActorIterator<AGGGranada> I(GetWorld()); I; ++I) { const AGGSoldado* Q = Cast<AGGSoldado>(I->GetInstigator()); if (Q && Q->Bando != S->Bando && FVector::Dist(I->GetActorLocation(), S->GetActorLocation()) < I->Radio) { Txt(TEXT("¡GRANADA CERCA!"), CX, CY+130*K, 30, FLinearColor(1, .35f, .1f), 1, true); break; } }
	if (!(S->Primera() && S->Apunta()))
	{	// en primera persona apuntando se usan las miras del arma
		const float G = (S->Apunta() ? 7 : 14+S->GetVelocity().Size2D()*.03f)*K, L = 10*K, A = FMath::Max(2*K, 1.f); const FLinearColor C = bAmigo ? FLinearColor(.3f, 1, .4f, .9f) : B; DrawRect(C, CX-G-L, CY-A/2, L, A); DrawRect(C, CX+G, CY-A/2, L, A); DrawRect(C, CX-A/2, CY-G-L, A, L); DrawRect(C, CX-A/2, CY+G, A, L);
	}
	if (S->MarcaImpacto > 0) for (int32 i = 0; i < 4; i++) { const float DX = i%2 ? 1 : -1, DY = i/2 ? 1 : -1; DrawLine(CX+DX*8*K, CY+DY*8*K, CX+DX*20*K, CY+DY*20*K, FLinearColor(1, .25f, .15f), 2.5f*K); }
	const float V = S->Vida/S->VidaMax; DrawRect(Fondo, 50*K, H-120*K, 360*K, 70*K); DrawRect(UGGPartida::Bandos[S->Bando].Color, 50*K, H-120*K, 5*K, 70*K); Txt(S->Nombre, 70*K, H-112*K, 18, Blanco, 0, true); Txt(FString::FromInt(FMath::CeilToInt(S->Vida)), 395*K, H-114*K, 22, Blanco, 2, true); DrawRect(FLinearColor(0, 0, 0, .6f), 70*K, H-76*K, 325*K, 12*K); DrawRect(FLinearColor(FMath::Lerp(.85f, .25f, V), FMath::Lerp(.1f, .7f, V), .12f), 70*K, H-76*K, 325*K*V, 12*K);
	DrawRect(Fondo, W-330*K, H-150*K, 280*K, 100*K); Txt(FString::FromInt(S->Balas), W-190*K, H-146*K, 48, S->Balas ? Blanco : FLinearColor(1, .25f, .15f), 2, true); Txt(FString::Printf(TEXT("/ %d"), S->Reserva), W-178*K, H-122*K, 24, Gris); Txt(FString::Printf(TEXT("Granadas  %d"), S->Granadas), W-310*K, H-82*K, 17, Blanco); Txt(FString::Printf(TEXT("Bajas  %d"), S->Bajas), W-70*K, H-82*K, 17, Blanco, 2);
	if (!S->Balas) Txt(S->Reserva ? TEXT("Pulsa R para recargar") : TEXT("Sin munición"), CX, CY+60*K, 22, FLinearColor(1, .5f, .2f), 1, true);
	if (GetWorld()->GetTimeSeconds() < 8) Txt(TEXT("Esc: pausa y controles     V: primera / tercera persona     Tab: puntuación"), CX, H-90*K, 17, Gris, 1);
}

// -GGPruebaMenu: recorre los menus con raton y teclado y entra y sale de una partida
void AGGMarcador::PruebaMenu()
{
	struct FPaso { float T; const TCHAR* Nota; float X, Y; FKey T2; }; static float T = 0; static int32 N = 0; T += GetWorld()->DeltaRealTimeSeconds; AGGControl* PC = Cast<AGGControl>(GetOwningPlayerController()); if (!PC) return;
	auto Pulsa = [&](FKey Q) { for (EInputEvent E : {IE_Pressed, IE_Released}) PC->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), Q, E, FPlatformTime::Cycles64())); };
	static const FPaso P[] = {{1.5f, TEXT("clic JUGAR"), .16f, .42f, EKeys::LeftMouseButton}, {2.5f, TEXT("mapa Ciudad"), .39f, .25f, EKeys::LeftMouseButton}, {3.0f, TEXT("Veterano"), .61f, .545f, EKeys::LeftMouseButton}, {3.5f, TEXT("Legion"), .39f, .67f, EKeys::LeftMouseButton}, {4.0f, TEXT("Mujer"), .61f, .755f, EKeys::LeftMouseButton},
		{5.0f, TEXT("Escape"), .5f, .02f, EKeys::Escape}, {5.5f, TEXT("flecha abajo"), .9f, .02f, EKeys::Down}, {5.7f, TEXT("flecha abajo"), .9f, .02f, EKeys::Down}, {6.0f, TEXT("Enter en AJUSTES"), .9f, .02f, EKeys::Enter}, {6.6f, TEXT("mas sensibilidad"), .72f, .28f, EKeys::LeftMouseButton}, {7.2f, TEXT("Escape"), .5f, .02f, EKeys::Escape},
		{7.8f, TEXT("clic JUGAR"), .16f, .42f, EKeys::LeftMouseButton}, {8.6f, TEXT("EMPEZAR"), .85f, .92f, EKeys::LeftMouseButton}, {12.f, TEXT("pausa"), .5f, .02f, EKeys::Escape}, {13.f, TEXT("CONTINUAR"), .5f, .67f, EKeys::LeftMouseButton}, {14.f, TEXT("pausa"), .5f, .02f, EKeys::P}, {15.f, TEXT("SALIR AL MENU"), .5f, .87f, EKeys::LeftMouseButton}, {99.f, TEXT("-"), 0, 0, EKeys::A}};
	if (T < P[N].T) return; RatonPrueba = FVector2D(P[N].X, P[N].Y); RatonAntes = FVector2D(-9, -9); Raton = RatonPrueba*FVector2D(W, H); const UGGPartida* G = UGGPartida::De(this);
	UE_LOG(LogTemp, Warning, TEXT("GG MENU t=%.1f [%s] mapa %s pantalla %d | elegido mapa %d dif %d bando %d mujer %d sens %d"), T, P[N].Nota, *GetWorld()->GetMapName(), int32(Pantalla), G->Mapa, G->Dificultad, G->Bando, G->bMujer, G->Sensibilidad); Pulsa(P[N].T2); if (P[N].T2 == EKeys::LeftMouseButton && EnMenu()) bClic = true; if (P[N].T2 == EKeys::Enter) bEntrar = true; N++;
}
