// Ajustes de la partida, control del jugador y marcador con los menus (inicio, partida, pausa y final).
#pragma once
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GGMenu.generated.h"
class AGGSoldado; class AGGModo;

struct FGGDificultad { const TCHAR* Nombre; const TCHAR* Nota; float Dano, Reaccion, Dispersion; int32 Tiradores, Enemigos, Aliados; float Granada; };
struct FGGBando { const TCHAR* Nombre; const TCHAR* Nota; FLinearColor Color, Uniforme; };
struct FGGMapa { const TCHAR* Archivo; const TCHAR* Nombre; const TCHAR* Nota; };

/** Lo que se elige en el menu; pasa de un mapa a otro y se guarda en disco. */
UCLASS(Config = Game)
class GUERRAGAME_API UGGPartida : public UGameInstance
{
	GENERATED_BODY()
public:
	virtual void Init() override;
	UPROPERTY(Config) int32 Dificultad = 1;
	UPROPERTY(Config) int32 Bando = 0;
	UPROPERTY(Config) int32 Mapa = 0;
	UPROPERTY(Config) bool bMujer = false;
	UPROPERTY(Config) bool bPrimera = false;
	UPROPERTY(Config) bool bInvertirY = false;
	UPROPERTY(Config) int32 Sensibilidad = 10;      // decimas
	UPROPERTY(Config) int32 Volumen = 8;            // decimas
	UPROPERTY(Config) int32 Calidad = 3;
	void Aplica(); void Guarda();
	static UGGPartida* De(const UObject* O);
	static const FGGDificultad Dificultades[4]; static const FGGBando Bandos[2]; static const FGGMapa Mapas[4];
	const FGGDificultad& D() const { return Dificultades[FMath::Clamp(Dificultad, 0, 3)]; }
};

UCLASS()
class GUERRAGAME_API AGGControl : public APlayerController
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override;
	virtual bool InputKey(const FInputKeyEventArgs& P) override;
};

enum class EGGPantalla : uint8 { Nada, Inicio, Partida, Controles, Ajustes, Pausa, Fin };

UCLASS()
class GUERRAGAME_API AGGMarcador : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
	void Abre(EGGPantalla P); bool EnMenu() const { return Pantalla != EGGPantalla::Nada; }
	bool Tecla(FKey K, bool bPulsada);              // true = la usa el menu
	EGGPantalla Pantalla = EGGPantalla::Nada;
	FVector2D RatonPrueba = FVector2D(-1, -1);
protected:
	float K = 1, W = 0, H = 0; FVector2D Raton = FVector2D::ZeroVector, RatonAntes = FVector2D::ZeroVector; bool bClic = false, bEntrar = false; int32 Foco = 0, Orden = 0, Mover = 0; EGGPantalla Vuelve = EGGPantalla::Inicio; int32 Cargando = -1; FName Destino;
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture2D>> Fotos;
	UPROPERTY(Transient) TObjectPtr<UFont> Fuente;
	FVector2D Mide(const FString& T, float Tam, bool bNegrita) const;
	void Txt(const FString& T, float X, float Y, float Tam, FLinearColor C, int32 Al = 0, bool bNegrita = false, bool bSombra = true);
	bool Boton(const FString& T, float X, float Y, float An, float Al, bool bElegido = false, FLinearColor Color = FLinearColor(.93f, .55f, .12f), float Tam = 20, int32 Alinea = 1);
	bool Zona(float X, float Y, float An, float Al, bool& bEncima);
	void Panel(float X, float Y, float An, float Al, FLinearColor C) { DrawRect(C, X, Y, An, Al); }
	void Juego(const AGGSoldado* S); void Tabla(float Y); void Viaja(FName Mapa);
	void PruebaMenu();
	void PInicio(); void PPartida(); void PControles(); void PAjustes(); void PPausa(); void PFin();
};
