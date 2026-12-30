// Enemigos: rejilla para encontrar camino y el controlador que patrulla, busca, dispara y se cubre.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Controller.h"
#include "GGEnemigo.generated.h"
class AGGSoldado;

/** Mapa de casillas pisables, sacado de la geometria del nivel (no hace falta NavMesh). */
struct FGGRejilla
{
	void Construye(UWorld* W);
	void Refresca(UWorld* W);           // cajas que se mueven
	bool Camino(const FVector& A, const FVector& B, TArray<FVector>& Ruta) const;
	bool Libre(const FVector& P) const { const int32 I = Indice(P); return I >= 0 && Pisable(I); }
	bool Recta(const FVector& A, const FVector& B) const;
	int32 Cercana(const FVector& P) const;
	FVector Centro(int32 I) const { return FVector(X0+(I%NX+.5f)*Lado, Y0+(I/NX+.5f)*Lado, Alto[I]); }
	int32 Indice(const FVector& P) const { const int32 X = FMath::FloorToInt((P.X-X0)/Lado), Y = FMath::FloorToInt((P.Y-Y0)/Lado); return X < 0 || Y < 0 || X >= NX || Y >= NY ? -1 : Y*NX+X; }
	bool Pisable(int32 I) const { return Fijo[I] && !Movil[I]; }
	int32 NX = 0, NY = 0; float X0 = 0, Y0 = 0, Lado = 60; double Refrescada = -10;
	TArray<float> Alto; TArray<bool> Fijo, Movil;
};

UCLASS()
class GUERRAGAME_API AGGEnemigo : public AController
{
	GENERATED_BODY()
public:
	AGGEnemigo();
	virtual void Tick(float Dt) override;
	void Avisa(const FVector& Donde, float Segundos = 9);         // un ruido, un disparo recibido o un companero que da la voz
	static void Ruido(UWorld* W, const FVector& Donde, float Radio, int32 Bando);      // Bando = quien lo hace (-1: cualquiera)
	UPROPERTY(EditAnywhere, Category = "Enemigo") float Vista = 2300;
	UPROPERTY(EditAnywhere, Category = "Enemigo") float Reaccion = .65f;
	UPROPERTY(EditAnywhere, Category = "Enemigo") float Dispersion = 1.7f;     // grados
	UPROPERTY(EditAnywhere, Category = "Enemigo") int32 TiradoresALaVez = 3;
	UPROPERTY(EditAnywhere, Category = "Enemigo") float ProbGranada = .35f;
	bool Ataca() const { return bVe; }
	FString Estado() const { return Modo; }
protected:
	bool VeA(const AGGSoldado* S, const AGGSoldado* J) const;
	void VeteA(const FVector& P); FVector Sigue(float Dt); void Gira(const FVector& A, float Vel, float Dt); void Cubrete(const AGGSoldado* S, const AGGSoldado* J); void Olvida();
	bool bVe = false, bCubriendose = false; float TVisto = 0, TPerdido = 99, Alerta = 0, SigVista = 0, SigTiro = 0, SigPaso = 0, SigPlan = 0, TAtasco = 0, Lado = 0; int32 Rafaga = 0, Paso = 0;
	FVector Ultima = FVector::ZeroVector, Casa = FVector::ZeroVector; bool bCasa = false; TWeakObjectPtr<AGGSoldado> Blanco; TArray<FVector> Ruta; FString Modo = TEXT("patrulla");
};
