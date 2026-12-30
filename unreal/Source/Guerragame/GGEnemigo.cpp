#include "GGEnemigo.h"
#include "GGMenu.h"
#include "GGObjetos.h"
#include "GGSoldado.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

// ---------------------------------------------------------------- rejilla
void FGGRejilla::Construye(UWorld* W)
{
	FBox B(ForceInit); for (TActorIterator<AStaticMeshActor> I(W); I; ++I) if (!I->ActorHasTag("Decorado") && I->GetStaticMeshComponent()->GetCollisionObjectType() == ECC_WorldStatic) B += I->GetComponentsBoundingBox();
	if (!B.IsValid) return;
	X0 = B.Min.X; Y0 = B.Min.Y; NX = FMath::Clamp(FMath::CeilToInt(B.GetSize().X/Lado), 1, 250); NY = FMath::Clamp(FMath::CeilToInt(B.GetSize().Y/Lado), 1, 250);
	Alto.Init(0, NX*NY); Fijo.Init(false, NX*NY); Movil.Init(false, NX*NY); int32 N = 0; const FCollisionObjectQueryParams E(ECC_WorldStatic);
	for (int32 I = 0; I < NX*NY; I++)
	{
		const FVector P = Centro(I); TArray<FHitResult> L; W->LineTraceMultiByObjectType(L, FVector(P.X, P.Y, B.Max.Z+50), FVector(P.X, P.Y, B.Min.Z-50), E); L.Sort([](const FHitResult& A, const FHitResult& C) { return A.ImpactPoint.Z < C.ImpactPoint.Z; });
		for (const FHitResult& H : L)
		{	// el suelo mas bajo en el que se cabe de pie: asi tambien vale el interior de las casas
			if (H.ImpactNormal.Z < .75f || W->OverlapAnyTestByObjectType(FVector(P.X, P.Y, H.ImpactPoint.Z+104), FQuat::Identity, E, FCollisionShape::MakeCapsule(37, 90))) continue;
			Alto[I] = H.ImpactPoint.Z; Fijo[I] = true; N++; break;
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("GG REJILLA %dx%d pisables %d"), NX, NY, N);
}
void FGGRejilla::Refresca(UWorld* W)
{
	if (W->GetTimeSeconds()-Refrescada < 1.5 || !NX) return; Refrescada = W->GetTimeSeconds(); Movil.Init(false, NX*NY);
	for (TActorIterator<AStaticMeshActor> A(W); A; ++A)
	{
		const UStaticMeshComponent* C = A->GetStaticMeshComponent(); if (!C->IsSimulatingPhysics() || C->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Block) continue;
		const FBox B = C->Bounds.GetBox().ExpandBy(FVector(30, 30, 0));
		for (int32 Y = FMath::Max(0, FMath::FloorToInt((B.Min.Y-Y0)/Lado)); Y <= FMath::Min(NY-1, FMath::FloorToInt((B.Max.Y-Y0)/Lado)); Y++)
			for (int32 X = FMath::Max(0, FMath::FloorToInt((B.Min.X-X0)/Lado)); X <= FMath::Min(NX-1, FMath::FloorToInt((B.Max.X-X0)/Lado)); X++)
			{	const int32 I = Y*NX+X; const FVector P = Centro(I); if (B.IsInsideXY(P) && B.Max.Z > P.Z+20 && B.Min.Z < P.Z+180) Movil[I] = true; }
	}
}
int32 FGGRejilla::Cercana(const FVector& P) const
{
	const int32 X = FMath::FloorToInt((P.X-X0)/Lado), Y = FMath::FloorToInt((P.Y-Y0)/Lado); int32 Mejor = -1; float D = MAX_flt;
	for (int32 J = Y-4; J <= Y+4; J++) for (int32 I = X-4; I <= X+4; I++)
	{
		if (I < 0 || J < 0 || I >= NX || J >= NY || !Pisable(J*NX+I)) continue; const FVector C = Centro(J*NX+I);
		const float E = FVector::Dist2D(C, P)+3*FMath::Abs(C.Z+92-P.Z); if (E < D) { D = E; Mejor = J*NX+I; }
	}
	return Mejor;
}
bool FGGRejilla::Recta(const FVector& A, const FVector& B) const
{
	const int32 N = FMath::CeilToInt(FVector::Dist2D(A, B)/20); int32 Antes = -1;
	for (int32 K = 0; K <= N; K++) { const int32 I = Indice(FMath::Lerp(A, B, N ? float(K)/N : 0)); if (I < 0 || !Pisable(I) || (Antes >= 0 && FMath::Abs(Alto[I]-Alto[Antes]) > 40)) return false; Antes = I; }
	return true;
}
bool FGGRejilla::Camino(const FVector& A, const FVector& B, TArray<FVector>& Ruta) const
{	// A* de ocho direcciones y despues se quitan los puntos que sobran
	Ruta.Reset(); if (!NX) return false; const int32 S = Cercana(A), F = Cercana(B); if (S < 0 || F < 0) return false;
	struct FNodo { float C; int32 I; bool operator<(const FNodo& O) const { return C < O.C; } };
	TArray<float> G; G.Init(MAX_flt, NX*NY); TArray<int32> De; De.Init(-1, NX*NY); TArray<bool> Hecho; Hecho.Init(false, NX*NY); TArray<FNodo> Cola; G[S] = 0; Cola.HeapPush({0, S});
	auto H = [&](int32 I) { return FVector2D(I%NX-F%NX, I/NX-F/NX).Size(); };
	while (Cola.Num())
	{
		FNodo N; Cola.HeapPop(N); if (N.I == F) break; if (Hecho[N.I]) continue; Hecho[N.I] = true; const int32 X = N.I%NX, Y = N.I/NX;
		for (int32 DY = -1; DY <= 1; DY++) for (int32 DX = -1; DX <= 1; DX++)
		{
			const int32 U = X+DX, V = Y+DY, I = V*NX+U; if ((!DX && !DY) || U < 0 || V < 0 || U >= NX || V >= NY || !Pisable(I) || Hecho[I] || FMath::Abs(Alto[I]-Alto[N.I]) > 40) continue;
			if (DX && DY && (!Pisable(Y*NX+U) || !Pisable(V*NX+X))) continue;
			const float C = G[N.I]+(DX && DY ? 1.4142f : 1.f); if (C < G[I]) { G[I] = C; De[I] = N.I; Cola.HeapPush({float(C+H(I)), I}); }
		}
	}
	if (F != S && De[F] < 0) return false;
	TArray<FVector> P; for (int32 I = F; I >= 0; I = De[I]) P.Insert(Centro(I), 0);
	for (int32 I = 0; I < P.Num()-1;) { int32 J = P.Num()-1; while (J > I+1 && !Recta(P[I], P[J])) J--; Ruta.Add(P[J]); I = J; }
	if (!Ruta.Num()) Ruta.Add(P.Last()); return true;
}

// ---------------------------------------------------------------- controlador
static FGGRejilla* Rejilla(const UObject* O) { AGGModo* M = O->GetWorld()->GetAuthGameMode<AGGModo>(); return M ? M->Rejilla.Get() : nullptr; }
static FVector Ojos(const AGGSoldado* S) { return S->GetActorLocation()+FVector(0, 0, S->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-22); }
static bool Tapado(UWorld* W, const FVector& A, const FVector& B)
{
	FCollisionObjectQueryParams T; T.AddObjectTypesToQuery(ECC_WorldStatic); T.AddObjectTypesToQuery(ECC_PhysicsBody); FHitResult H; return W->LineTraceSingleByObjectType(H, A, B, T);
}
AGGEnemigo::AGGEnemigo() { PrimaryActorTick.bCanEverTick = true; }
void AGGEnemigo::Olvida() { bVe = bCubriendose = false; TVisto = Alerta = 0; TPerdido = 99; Rafaga = 0; Ruta.Reset(); SigPlan = 1; Modo = TEXT("patrulla"); }
void AGGEnemigo::Avisa(const FVector& D, float Seg) { if (!bVe) { if (Alerta <= 0) SigPlan = FMath::FRandRange(.2f, .7f); Ultima = D; } Alerta = FMath::Max(Alerta, Seg); }
void AGGEnemigo::Ruido(UWorld* W, const FVector& D, float R, int32 Quien) { for (TActorIterator<AGGEnemigo> I(W); I; ++I) if (const AGGSoldado* S = Cast<AGGSoldado>(I->GetPawn())) if (S->Bando != Quien && FVector::Dist(S->GetActorLocation(), D) < R) I->Avisa(D); }
bool AGGEnemigo::VeA(const AGGSoldado* S, const AGGSoldado* J) const
{
	const FVector A = Ojos(S), B = Ojos(J), D = B-A; if (D.Size() > (Alerta > 0 ? Vista*1.25f : Vista)) return false;
	const float Cono = Alerta > 0 ? -.2f : .4f; if (D.Size() > 250 && FVector::DotProduct(D.GetSafeNormal2D(), GetControlRotation().Vector().GetSafeNormal2D()) < Cono) return false;
	return !Tapado(GetWorld(), A, B) || !Tapado(GetWorld(), A, J->GetActorLocation());
}
void AGGEnemigo::VeteA(const FVector& P) { TAtasco = 0; if (FGGRejilla* R = Rejilla(this)) R->Camino(GetPawn()->GetActorLocation(), P, Ruta); }
FVector AGGEnemigo::Sigue(float Dt)
{
	const APawn* S = GetPawn(); const FVector P = S->GetActorLocation(); while (Ruta.Num() && FVector::Dist2D(P, Ruta[0]) < 40) Ruta.RemoveAt(0);
	if (!Ruta.Num()) return FVector::ZeroVector;
	TAtasco = S->GetVelocity().Size2D() < 25 ? TAtasco+Dt : 0; if (TAtasco > 1) { const FVector F = Ruta.Last(); VeteA(F); if (!Ruta.Num()) return FVector::ZeroVector; }
	return (Ruta[0]-P).GetSafeNormal2D();
}
void AGGEnemigo::Gira(const FVector& A, float Vel, float Dt)
{
	const FRotator R = (A-Ojos(Cast<AGGSoldado>(GetPawn()))).Rotation(); SetControlRotation(FMath::RInterpConstantTo(GetControlRotation(), FRotator(R.Pitch, R.Yaw, 0), Dt, Vel));
}
void AGGEnemigo::Cubrete(const AGGSoldado* S, const AGGSoldado* J)
{	// la casilla mas cercana que el jugador no ve y a la que se llega andando
	FGGRejilla* R = Rejilla(this); if (!R) return; const FVector P = S->GetActorLocation(), O = Ojos(J); TArray<TPair<float, FVector>> C;
	for (float X = -720; X <= 720; X += 120) for (float Y = -720; Y <= 720; Y += 120)
	{
		const FVector Q = P+FVector(X, Y, 0); if (!R->Libre(Q)) continue; const FVector Z = R->Centro(R->Indice(Q)); const float D = FVector::Dist(Z+FVector(0, 0, 92), P);
		if (FVector::Dist2D(Z, O) > 350 && Tapado(GetWorld(), O, Z+FVector(0, 0, 85))) C.Add({D, Z});
	}
	C.Sort([](const TPair<float, FVector>& A, const TPair<float, FVector>& B) { return A.Key < B.Key; });
	for (int32 I = 0; I < FMath::Min(3, C.Num()); I++) { VeteA(C[I].Value); if (Ruta.Num()) { bCubriendose = true; return; } }
}
void AGGEnemigo::Tick(float Dt)
{
	Super::Tick(Dt); AGGSoldado* S = Cast<AGGSoldado>(GetPawn()); if (!S) return; if (S->Muerto()) { Olvida(); return; }
	if (!bCasa) { bCasa = true; Casa = S->GetActorLocation(); SetControlRotation(S->GetActorRotation()); SigPlan = FMath::FRandRange(1.f, 5.f); SigVista = FMath::FRand()*.12f;
		if (const UGGPartida* P = UGGPartida::De(this)) if (S->Bando != P->Bando) { Reaccion = P->D().Reaccion; Dispersion = P->D().Dispersion; TiradoresALaVez = P->D().Tiradores; ProbGranada = P->D().Granada; }      // los companeros van siempre en normal
	}
	static const bool bPaz = FParse::Param(FCommandLine::Get(), TEXT("GGPrueba")) || FParse::Param(FCommandLine::Get(), TEXT("GGPaz")); AGGModo* M = GetWorld()->GetAuthGameMode<AGGModo>(); if (bPaz || !M || M->bMenu || M->bFin) return;
	if (FGGRejilla* R = Rejilla(this)) R->Refresca(GetWorld());
	AGGSoldado* J = Blanco.Get(); if (J && J->Muerto()) { Olvida(); Blanco = J = nullptr; }
	SigTiro -= Dt; SigPaso -= Dt; SigPlan -= Dt; SigVista -= Dt; Alerta = FMath::Max(0.f, Alerta-Dt);
	if (SigVista <= 0)
	{
		SigVista = .12f; const bool bAntes = bVe; AGGSoldado* Q = nullptr; float DQ = MAX_flt;
		for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (S->Hostil(*I) && !I->Muerto()) { const float D = S->GetDistanceTo(*I)*(*I == J ? .7f : 1); if (D < DQ && VeA(S, *I)) { DQ = D; Q = *I; } }      // el rival visible mas cercano, sin cambiar a cada momento
		bVe = Q != nullptr; if (Q) { if (J != Q) TVisto = FMath::Min(TVisto, Reaccion*.5f); Blanco = J = Q; }
		if (bVe) { if (!bAntes) { UE_LOG(LogTemp, Warning, TEXT("GG VE %s a %.0f cm"), *S->GetName(), S->GetDistanceTo(J)); Rafaga = 0; SigPaso = 0; if (!bCubriendose) Ruta.Reset(); for (TActorIterator<AGGEnemigo> I(GetWorld()); I; ++I) if (const AGGSoldado* C = Cast<AGGSoldado>(I->GetPawn())) if (*I != this && C->Bando == S->Bando && S->GetDistanceTo(C) < 900) I->Avisa(J->GetActorLocation()); } Alerta = 14; Ultima = J->GetActorLocation(); }
		else if (bAntes) { SigPlan = FMath::FRandRange(.5f, 1.4f); TPerdido = 0; }
	}
	const bool bVivo = J && !J->Muerto(); TVisto = bVe ? TVisto+Dt : FMath::Max(0.f, TVisto-Dt*.5f); if (!bVe) TPerdido += Dt;
	FVector Dir = Sigue(Dt); bool bApunta = false, bCorre = false;
	if (bCubriendose && (!Ruta.Num() || (S->Balas > 0 && !S->Recargando()))) { bCubriendose = false; Ruta.Reset(); Dir = FVector::ZeroVector; }
	if (S->Balas <= 0 && !S->Recargando()) { S->Reserva = 90; S->Recargar(); if (bVivo && Alerta > 0) Cubrete(S, J); }
	if (bVe && bVivo)
	{
		Modo = bCubriendose ? TEXT("cubrirse") : TEXT("atacar"); bApunta = true; const FVector Punto = J->GetActorLocation()+FVector(0, 0, 18); Gira(Punto, 260, Dt); const float D = S->GetDistanceTo(J);
		if (!bCubriendose)
		{	// se mueve de lado, se acerca si esta lejos y retrocede si esta encima
			if (SigPaso <= 0) { SigPaso = FMath::FRandRange(.8f, 2.2f); Lado = FMath::RandRange(-1, 1); }
			const FVector H = (J->GetActorLocation()-S->GetActorLocation()).GetSafeNormal2D(); Dir = (FVector(-H.Y, H.X, 0)*Lado+H*(D > 1300 ? .9f : D < 380 ? -.9f : 0)).GetClampedToMaxSize(1);
			FGGRejilla* R = Rejilla(this); if (R && !Dir.IsNearlyZero() && !R->Recta(S->GetActorLocation(), S->GetActorLocation()+Dir*90) && R->Libre(S->GetActorLocation())) { Lado = -Lado; Dir = FVector::ZeroVector; }
		}
		const float Error = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(GetControlRotation().Vector(), (Punto-Ojos(S)).GetSafeNormal()), -1.f, 1.f)));
		if (TVisto > Reaccion && Error < 5 && SigTiro <= 0 && S->Balas > 0 && !S->Recargando())
		{
			int32 Otros = 0; for (TActorIterator<AGGEnemigo> I(GetWorld()); I; ++I) if (*I != this && I->Rafaga > 0 && I->Blanco == Blanco) Otros++;
			FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(S); const bool bAmigo = GetWorld()->LineTraceSingleByObjectType(H, Ojos(S), Punto, FCollisionObjectQueryParams(ECC_Pawn), Q) && H.GetActor() != J;
			if (Rafaga <= 0 && (Otros >= TiradoresALaVez || bAmigo)) SigTiro = .3f;
			else
			{
				if (Rafaga <= 0) Rafaga = FMath::RandRange(2, 4);
				const float Disp = Dispersion*(1+J->GetVelocity().Size2D()/300+S->GetVelocity().Size2D()/250)*(TVisto < 2 ? 1.6f : 1);
				S->DisparaHacia(FMath::VRandCone((Punto-Ojos(S)).GetSafeNormal(), FMath::DegreesToRadians(Disp))); Rafaga--; SigTiro = Rafaga > 0 ? FMath::FRandRange(.24f, .4f) : FMath::FRandRange(.9f, 1.9f);
			}
		}
	}
	else if (Alerta > 0)
	{	// va a donde lo vio u oyo por ultima vez; si esta escondido, a veces le tira una granada
		Rafaga = 0; Modo = bCubriendose ? TEXT("cubrirse") : TEXT("buscar"); const float D = FVector::Dist2D(S->GetActorLocation(), Ultima);
		if (!bCubriendose && SigPlan <= 0)
		{
			SigPlan = 1.6f;
			if (TPerdido > 1 && TPerdido < 8 && D > 420 && D < 1700 && S->Granadas > 0 && FMath::FRand() < ProbGranada) { Gira(Ultima, 9999, 1); S->GranadaA(Ultima-FVector(0, 0, 85)); Ruta.Reset(); SigPlan = 2.6f; }
			else if (D > 130) VeteA(Ultima);
			else { const FVector N = S->GetActorLocation()+FMath::VRand()*FVector(700, 700, 0); if (Rejilla(this) && Rejilla(this)->Libre(N)) VeteA(N); }
		}
		bApunta = D < 700; bCorre = !bApunta; Gira(Ruta.Num() && !Dir.IsNearlyZero() ? S->GetActorLocation()+Dir*400+FVector(0, 0, 60) : Ultima, 300, Dt);
	}
	else
	{
		Modo = TEXT("patrulla"); Rafaga = 0;
		if (M->bEquipos)
		{	// en partida se avanza hacia donde anda el otro bando, cada uno por su lado
			if (!Ruta.Num() && SigPlan <= 0)
			{
				SigPlan = FMath::FRandRange(.4f, 1.5f); TArray<AGGSoldado*> L; for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (S->Hostil(*I) && !I->Muerto()) L.Add(*I); FGGRejilla* R = Rejilla(this);
				if (R && R->NX) { FVector N = L.Num() && FMath::FRand() < .65f ? L[FMath::RandRange(0, L.Num()-1)]->GetActorLocation()+FMath::VRand()*FVector(900, 900, 0) : FVector(R->X0+FMath::FRand()*R->NX*R->Lado, R->Y0+FMath::FRand()*R->NY*R->Lado, Casa.Z); if (R->Libre(N)) VeteA(N); }
			}
			bCorre = Ruta.Num() && FVector::Dist2D(Ruta.Last(), S->GetActorLocation()) > 500;
		}
		else if (!Ruta.Num() && SigPlan <= 0) { SigPlan = FMath::FRandRange(3.f, 7.f); FGGRejilla* R = Rejilla(this); const FVector N = Casa+FMath::VRand()*FVector(550, 550, 0); if (R && R->Libre(N) && FMath::Abs(R->Centro(R->Indice(N)).Z+92-Casa.Z) < 60) VeteA(N); }
		if (Ruta.Num() && !Dir.IsNearlyZero()) Gira(S->GetActorLocation()+Dir*400+FVector(0, 0, 60), 200, Dt);
	}
	for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (*I != S && !I->Muerto() && !Dir.IsNearlyZero() && S->GetDistanceTo(*I) < 120) Dir += (S->GetActorLocation()-I->GetActorLocation()).GetSafeNormal2D()*.8f;     // no chocar entre ellos
	S->Orden(Dir.GetClampedToMaxSize(1), bApunta, bCorre, Dt);
}
