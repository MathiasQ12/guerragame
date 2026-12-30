#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GGSoldado.generated.h"
class USpringArmComponent; class UCameraComponent; class UPoseableMeshComponent; class UGGAnim;

/** Soldado del juego. Lo lleva el jugador (tercera o primera persona) o, si no, AGGEnemigo. */
UCLASS()
class GUERRAGAME_API AGGSoldado : public ACharacter
{
	GENERATED_BODY()
public:
	AGGSoldado();
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") bool bMujer = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") int32 Bando = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") FString Nombre;
	FString UltimoAgresor; int32 Muertes = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float VidaMax = 100;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") int32 Cargador = 15;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float Dano = 25;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float DanoEnemigo = 9;      // lo que quita cada bala de un enemigo
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") bool bPrimera = false;           // V cambia de vista
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float VelAndar = 165;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float VelCorrer = 420;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Soldado") float VelApuntar = 125;
	UPROPERTY(BlueprintReadOnly, Category = "Soldado") float Vida = 100;
	int32 Balas = 15, Reserva = 90, Granadas = 5, Bajas = 0; float MarcaImpacto = 0, Herido = 0; FVector HeridoDe = FVector::ZeroVector;

	virtual void OnConstruction(const FTransform& T) override;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void CalcCamera(float Dt, FMinimalViewInfo& Vista) override;
	virtual void SetupPlayerInputComponent(UInputComponent* I) override;
	virtual float TakeDamage(float D, const FDamageEvent& E, AController* Quien, AActor* Causa) override;
	bool Hostil(const AGGSoldado* O) const { return O && O->Bando != Bando; }
	bool Muerto() const { return Vida <= 0; }
	bool Apunta() const { return bApunta; }
	bool EnCombate() const { return bApunta || Combate > 0 || (Primera() && !bCorriendo); }
	bool Primera() const { return bPrimera && !Muerto() && IsPlayerControlled(); }
	bool Recargando() const { return bRecargando; }
	float PitchMira() const;
	float SubeManos() const { return !Primera() ? 0 : bRecargando ? 27 : bLanzando ? 16 : 0; }
	bool Corre() const { return bCorriendo; }      // en primera persona, grados para que las manos entren en cuadro
	UGGAnim* Anim() const;
	void Disparar(); void Recargar(); void LanzarGranada(); void Cambiar(); void Saltar(); void Agachar(); void CambiarVista();
	void Orden(const FVector& Dir, bool bMira, bool bCorre, float Dt); void DisparaHacia(const FVector& Dir); void GranadaA(const FVector& P);      // para la IA
protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Brazo;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camara;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPoseableMeshComponent> Pistola;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Granada;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPoseableMeshComponent> Cuerpo;      // el propio cuerpo sin cabeza, en primera persona
	void Tiro(const FVector& O, const FVector& Dir); void Postura(bool bCorre, float Dt); void PonVista(); void Ojo(FVector& O, FRotator& R) const; void PruebaPrimera(float Dt);
	bool bCorriendo = false, bVistaPrimera = false, bOjo = false, bObjetivo = false; float MiraP = 0, TSinDano = 0; FVector OjoLocal = FVector::ZeroVector, Objetivo = FVector::ZeroVector;
	class UGGPartida* Ajustes() const; class AGGModo* Modo() const;
	void Viste(); void Entrada(float Dt); void PiezasPistola(float Dt); void Morir(); void Reaparecer(); void SueltaGranada(); void Suena(const TCHAR* N, float Vol = 1);
	bool bApunta = false, bRecargando = false, bLanzando = false, bSoltada = false, bArmaCaida = false; float Combate = 0, Espera = 0, Corredera = 0, TMuerte = 0; FVector Corredera0 = FVector::ZeroVector; FTransform Inicio; bool bPiezas = false;
	void Prueba(float Dt); float TPrueba = -1; int32 PasoPrueba = 0;
};
