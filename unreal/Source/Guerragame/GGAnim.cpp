#include "GGAnim.h"
#include "GGSoldado.h"
#include "GameFramework/CharacterMovementComponent.h"

static void Extrae(const FGGMuestra& M, FPoseContext& P)
{
	FAnimationPoseData D(P); P.ResetToRefPose();
	M.Sec->GetAnimationPose(D, FAnimExtractContext((double)M.T, false, FDeltaTimeRecord(), M.bCiclo));
}

bool FGGProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose(); float Suma = 0;
	for (const FGGMuestra& M : Base)
	{
		if (!M.Sec || M.Peso < .001f) continue;
		FPoseContext P(this); Extrae(M, P); Suma += M.Peso; const float A = M.Peso/Suma;
		for (FCompactPoseBoneIndex B : Output.Pose.ForEachBoneIndex()) { if (A >= 1.f) Output.Pose[B] = P.Pose[B]; else Output.Pose[B].BlendWith(P.Pose[B], A); }
	}
	const FBoneContainer& BC = Output.Pose.GetBoneContainer();
	auto Indice = [&BC](const TCHAR* N) { const int32 I = BC.GetPoseBoneIndexForBoneName(N); return I == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : BC.MakeCompactPoseIndex(FMeshPoseBoneIndex(I)); };
	const FCompactPoseBoneIndex Cintura = Indice(TEXT("spine_01"));
	if (BajaRaiz != 0) Output.Pose[FCompactPoseBoneIndex(0)].AddToTranslation(FVector(0, 0, -BajaRaiz));
	for (const FGGMuestra* Capa : {&Arriba, &Accion}) if (Capa->Sec && Capa->Peso > .001f)
	{
		FPoseContext P(this); Extrae(*Capa, P); TArray<bool> Sup; Sup.SetNumZeroed(Output.Pose.GetNumBones());
		for (FCompactPoseBoneIndex B : Output.Pose.ForEachBoneIndex())
		{
			const FCompactPoseBoneIndex Pa = Output.Pose.GetParentBoneIndex(B);
			Sup[B.GetInt()] = B == Cintura || (Pa.GetInt() != INDEX_NONE && Sup[Pa.GetInt()]);
			Output.Pose[B].BlendWith(P.Pose[B], Capa->Peso*(Sup[B.GetInt()] ? 1.f : Capa == &Accion ? Piernas : 0.f));
		}
	}
	if (FMath::Abs(Pitch) > .05f && Cintura.GetInt() != INDEX_NONE)
	{	// la columna se inclina hacia donde apunta la camara, repartido en tres huesos
		for (const TCHAR* N : {TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03")})
		{
			const FCompactPoseBoneIndex B = Indice(N); if (B.GetInt() == INDEX_NONE) continue;
			FQuat Pq = FQuat::Identity; for (FCompactPoseBoneIndex I = Output.Pose.GetParentBoneIndex(B); I.GetInt() != INDEX_NONE; I = Output.Pose.GetParentBoneIndex(I)) Pq = Output.Pose[I].GetRotation()*Pq;
			const FQuat D(FVector::XAxisVector, FMath::DegreesToRadians(Pitch/3)); Output.Pose[B].SetRotation(Pq.Inverse()*D*Pq*Output.Pose[B].GetRotation());
		}
	}
	if (Total.Sec && Total.Peso > .001f) { FPoseContext P(this); Extrae(Total, P); for (FCompactPoseBoneIndex B : Output.Pose.ForEachBoneIndex()) Output.Pose[B].BlendWith(P.Pose[B], Total.Peso); }
	Output.Pose.NormalizeRotations(); return true;
}

void UGGAnim::CargaClips(const FString& Carpeta, float Escala)
{
	Clips.Reset(); Kv = Escala;
	for (const TCHAR* N : {TEXT("reposo"), TEXT("apuntar"), TEXT("agachado"), TEXT("caminar"), TEXT("caminar_apuntando"), TEXT("caminar_atras"), TEXT("lateral_izquierda"), TEXT("lateral_derecha"), TEXT("correr"),
		TEXT("agachado_caminar"), TEXT("disparar"), TEXT("recargar"), TEXT("lanzar_granada"), TEXT("saltar"), TEXT("impacto"), TEXT("morir")})
	{
		UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%s/Animaciones/A_pistola_%s.A_pistola_%s"), *Carpeta, N, N));
		if (S) Clips.Add(N, S); else UE_LOG(LogTemp, Error, TEXT("GG falta el clip %s en %s"), N, *Carpeta);
	}
}
void UGGAnim::Accion(FName C, float In, float Out) { AccClip = C; AccT = 0; AccIn = In; AccOut = Out; }
void UGGAnim::Muere() { MuerteClip = "morir"; MuerteT = 0; AccClip = NAME_None; }
void UGGAnim::Revive() { MuerteClip = NAME_None; MuertePeso = 0; AccClip = NAME_None; AccPeso = 0; }
FString UGGAnim::Resumen() const { FString R; for (auto& P : Pesos) if (P.Value > .05f) R += FString::Printf(TEXT("%s=%.2f "), *P.Key.ToString(), P.Value); return R+(AccClip.IsNone() ? TEXT("") : *FString::Printf(TEXT("[%s %.2f]"), *AccClip.ToString(), AccT)); }

void UGGAnim::NativeUpdateAnimation(float Dt)
{
	FGGProxy& X = GetProxyOnGameThread<FGGProxy>(); X.Base.Reset(); AGGSoldado* S = Cast<AGGSoldado>(TryGetPawnOwner()); if (!S || !Clips.Num()) return;
	const UCharacterMovementComponent* M = S->GetCharacterMovement(); const FVector V = S->GetActorTransform().InverseTransformVectorNoScale(S->GetVelocity()); const float Vel = V.Size2D();
	const bool bAire = M->IsFalling(), bAgachado = S->IsCrouched(), bCombate = S->EnCombate(), bAnda = Vel > 12;
	Reloj += Dt; Quieto = FMath::FInterpConstantTo(Quieto, bAnda || bAire || bAgachado ? 0 : 1, Dt, 6); PitchS = FMath::FInterpTo(PitchS, (bCombate || S->Primera()) && !S->Muerto() ? S->PitchMira() : 0, Dt, S->Primera() ? 40 : 14);
	// ---- pesos objetivo; la velocidad de cada clip es aquella a la que los pies no patinan (animaciones.json)
	TMap<FName, float> Obj; float Ritmo = 0; auto Pon = [&](FName N, float P, float VelClip, float Dur) { if (P > 0) { Obj.Add(N, P); Ritmo += P*FMath::Clamp(Vel/(VelClip*Kv), .4f, 2.4f)/Dur; } };
	if (bAire) Obj.Add("saltar", 1);
	else if (bAgachado) { if (bAnda) Pon("agachado_caminar", 1, 75.1f, 1.1f); else Obj.Add("agachado", 1); }
	else if (!bAnda) Obj.Add(bCombate ? "apuntar" : "reposo", 1);
	else if (bCombate)
	{
		const float F = V.X/Vel, L = V.Y/Vel, T = FMath::Abs(F)+FMath::Abs(L);
		Pon("caminar_apuntando", FMath::Max(F, 0.f)/T, 95.1f, 1.1f); Pon("caminar_atras", FMath::Max(-F, 0.f)/T, 80.1f, 1.1f); Pon("lateral_derecha", FMath::Max(L, 0.f)/T, 60, .8f); Pon("lateral_izquierda", FMath::Max(-L, 0.f)/T, 60, .8f);
	}
	else { const float R = FMath::Clamp((Vel-190)/120, 0.f, 1.f); Pon("caminar", 1-R, 115.1f, 1.1f); Pon("correr", R, 420.3f, .6667f); }
	Fase = FMath::Frac(Fase+Ritmo*Dt);
	for (auto& P : Obj) Pesos.FindOrAdd(P.Key);
	const float Vz0 = FMath::Max(M->JumpZVelocity, 1.f), U = FMath::Clamp((Vz0-S->GetVelocity().Z)/(2*Vz0), 0.f, 1.f); X.BajaRaiz = 0; float Tot = 0;
	for (auto& P : Pesos) { const float* O = Obj.Find(P.Key); P.Value = FMath::FInterpConstantTo(P.Value, O ? *O : 0, Dt, bAire ? 9 : 6); Tot += P.Value; }
	for (auto& P : Pesos)
	{
		TObjectPtr<UAnimSequence>* C = Clips.Find(P.Key); if (!C || P.Value < .001f) continue;
		FGGMuestra G; G.Sec = *C; G.Peso = P.Value/FMath::Max(Tot, .001f); const float L = (*C)->GetPlayLength(); const bool bEstatico = P.Key == "reposo" || P.Key == "apuntar" || P.Key == "agachado";
		G.T = bEstatico ? FMath::Fmod(Reloj, L) : Fase*L;
		if (P.Key == "saltar") { G.T = .34f+U*.45f; G.bCiclo = false; const float K = (G.T-.33f)/.47f; X.BajaRaiz = 4*27*K*(1-K)*G.Peso; }
		X.Base.Add(G);
	}
	// ---- accion de cintura para arriba
	ArribaP = FMath::FInterpConstantTo(ArribaP, bAgachado && bCombate ? 1 : 0, Dt, 6); X.Arriba = FGGMuestra(); if (TObjectPtr<UAnimSequence>* C = Clips.Find("apuntar")) { X.Arriba.Sec = *C; X.Arriba.T = FMath::Fmod(Reloj, (*C)->GetPlayLength()); X.Arriba.Peso = FMath::SmoothStep(0.f, 1.f, ArribaP); }
	X.Accion = FGGMuestra(); X.Piernas = Quieto; X.Pitch = PitchS;
	if (TObjectPtr<UAnimSequence>* C = Clips.Find(AccClip))
	{
		const float L = (*C)->GetPlayLength(); AccT += Dt; AccPeso = FMath::Min(FMath::Clamp(AccT/AccIn, 0.f, 1.f), FMath::Clamp((L-AccT)/AccOut, 0.f, 1.f));
		if (AccT >= L) { AccClip = NAME_None; AccPeso = 0; } else { X.Accion.Sec = *C; X.Accion.T = AccT; X.Accion.Peso = FMath::SmoothStep(0.f, 1.f, AccPeso); X.Accion.bCiclo = false; }
	}
	ManosS = FMath::FInterpTo(ManosS, S->Primera() && S->Corre() ? 48 : 0, Dt, 6); X.Pitch += ManosS;
	if (X.Accion.Sec) X.Pitch += S->SubeManos()*FMath::Min(FMath::SmoothStep(.12f, .5f, AccT), FMath::SmoothStep(0.f, .7f, X.Accion.Sec->GetPlayLength()-AccT));      // compensa lo que el clip baja las manos
	X.Total = FGGMuestra();
	if (TObjectPtr<UAnimSequence>* C = Clips.Find(MuerteClip)) { MuerteT += Dt; MuertePeso = FMath::Min(1.f, MuertePeso+Dt*8); X.Total.Sec = *C; X.Total.T = FMath::Min(MuerteT, (*C)->GetPlayLength()-.001f); X.Total.Peso = MuertePeso; X.Total.bCiclo = false; }
}
