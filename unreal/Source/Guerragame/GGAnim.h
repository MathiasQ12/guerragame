// Mezcla los clips importados segun el estado del soldado (sin Blueprint de animacion).
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "GGAnim.generated.h"

struct FGGMuestra { const UAnimSequence* Sec = nullptr; float T = 0, Peso = 0; bool bCiclo = true; };

USTRUCT()
struct FGGProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FGGProxy() {}
	FGGProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual bool Evaluate(FPoseContext& Output) override;
	TArray<FGGMuestra> Base;            // locomocion
	FGGMuestra Accion;                  // disparo, recarga, granada... de cintura para arriba
	FGGMuestra Total;                   // muerte: todo el cuerpo
	FGGMuestra Arriba;                  // agachado y apuntando: brazos y torso de apuntar
	float Piernas = 0;                  // cuanto de la accion llega a las piernas (1 = parado)
	float Pitch = 0;                    // inclinacion de la mira (grados)
	float BajaRaiz = 0;                 // el clip de salto ya sube el cuerpo: se descuenta
};

UCLASS(Transient)
class GUERRAGAME_API UGGAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	virtual void NativeUpdateAnimation(float Dt) override;
	void CargaClips(const FString& Carpeta, float Escala);
	void Accion(FName Clip, float Entrada = .10f, float Salida = .20f);
	void Muere(); void Revive();
	float TiempoAccion(FName Clip) const { return AccClip == Clip ? AccT : -1.f; }
	bool Tiene(FName C) const { return Clips.Contains(C) && Clips[C]; }
	FString Resumen() const;
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FGGProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	TMap<FName, float> Pesos;
	FName AccClip, MuerteClip; float AccT = 0, AccPeso = 0, AccIn = .1f, AccOut = .2f, MuerteT = 0, MuertePeso = 0, Fase = 0, Reloj = 0, Quieto = 1, PitchS = 0, Kv = 1, ArribaP = 0, ManosS = 0;
};
