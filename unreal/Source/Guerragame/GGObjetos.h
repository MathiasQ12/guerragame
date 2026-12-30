// Granada en vuelo, efectos visuales, marcador en pantalla y modo de juego.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GGEnemigo.h"
#include "GGObjetos.generated.h"
class APlayerStart; class AGGSoldado; class USphereComponent; class UPointLightComponent; class UStaticMeshComponent; class UMaterialInstanceDynamic;

UCLASS()
class GUERRAGAME_API AGGGranada : public AActor
{
	GENERATED_BODY()
public:
	AGGGranada();
	virtual void BeginPlay() override;
	void Lanza(const FVector& V);
	UPROPERTY(EditAnywhere, Category = "Granada") float Mecha = 2.8f;
	UPROPERTY(EditAnywhere, Category = "Granada") float Radio = 650;
	UPROPERTY(EditAnywhere, Category = "Granada") float DanoMax = 160;
protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Bola;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Malla;
	void Explota();
};

/** Destello simple: esfera luminosa que crece y se apaga, con luz. */
UCLASS()
class GUERRAGAME_API AGGEfecto : public AActor
{
	GENERATED_BODY()
public:
	AGGEfecto();
	virtual void Tick(float Dt) override;
	static void Crea(UWorld* W, const FVector& P, float R0, float R1, float Dur, FLinearColor Color, float Opacidad, float Luz, const FVector& Deriva = FVector::ZeroVector);
protected:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Esfera;
	UPROPERTY() TObjectPtr<UPointLightComponent> Foco;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	float T = 0, Dur = 1, R0 = 1, R1 = 1, Op = 1, Luz = 0; FVector Deriva = FVector::ZeroVector;
};

struct FGGAviso { FString Autor, Muerto, Arma; int32 De = 0, Victima = 1; float T = 0; };

/** Partida: por equipos en los mapas con salidas A y B; en los demas, practica contra los soldados colocados. */
UCLASS()
class GUERRAGAME_API AGGModo : public AGameModeBase
{
	GENERATED_BODY()
public:
	AGGModo();
	virtual void InitGame(const FString& Mapa, const FString& Opciones, FString& Error) override;
	virtual void StartPlay() override;
	virtual void Tick(float Dt) override;
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* C, const FTransform& T) override;
	virtual void FinishRestartPlayer(AController* C, const FRotator& R) override { Super::FinishRestartPlayer(C, bEquipos && C && C->GetPawn() ? C->GetPawn()->GetActorRotation() : R); }      // mirar al campo, no al muro
	FTransform Salida(int32 Bando) const;
	void Baja(const AGGSoldado* De, const AGGSoldado* V, const TCHAR* Arma);
	TSharedPtr<FGGRejilla> Rejilla; bool bMenu = false, bEquipos = false, bFin = false; int32 Puntos[2] = {0, 0}, Meta = 40; float Tiempo = 600; TArray<FGGAviso> Avisos;
protected:
	TArray<TObjectPtr<APlayerStart>> Salidas[2];
};
