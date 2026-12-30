#include "GGObjetos.h"
#include "GGSoldado.h"
#include "GGMenu.h"
#include "GameFramework/PlayerStart.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Components/SphereComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/DamageEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

extern ENGINE_API float GAverageFPS;
AGGGranada::AGGGranada()
{
	Bola = CreateDefaultSubobject<USphereComponent>("Bola"); RootComponent = Bola; Bola->InitSphereRadius(4.5f); Bola->SetCollisionProfileName("PhysicsActor"); Bola->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Bola->SetSimulatePhysics(true); Bola->BodyInstance.bUseCCD = true; Bola->SetAngularDamping(2.5f); Bola->SetLinearDamping(.15f);
	Malla = CreateDefaultSubobject<USkeletalMeshComponent>("Malla"); Malla->SetupAttachment(Bola); Malla->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
void AGGGranada::BeginPlay()
{
	Super::BeginPlay(); Bola->SetMassOverrideInKg(NAME_None, .6f); Malla->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Armas/Granada/SK_Granada.SK_Granada")));
	if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Armas/Granada/Animaciones/A_soltar_palanca.A_soltar_palanca"))) Malla->PlayAnimation(A, false);
	FTimerHandle H; GetWorldTimerManager().SetTimer(H, this, &AGGGranada::Explota, Mecha, false);
}
void AGGGranada::Lanza(const FVector& V) { Bola->IgnoreActorWhenMoving(GetOwner(), true); Bola->SetPhysicsLinearVelocity(V); Bola->SetPhysicsAngularVelocityInDegrees(GetActorRightVector()*500+GetActorUpVector()*150); }
void AGGGranada::Explota()
{
	const FVector P = GetActorLocation()+FVector(0, 0, 12); UWorld* W = GetWorld(); int32 Tocados = 0; AGGEnemigo::Ruido(W, P, 1800, -1);
	for (TActorIterator<AGGSoldado> I(W); I; ++I)
	{
		const float D = FVector::Dist(P, I->GetActorLocation()); FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(this); Q.AddIgnoredActor(*I);
		if (D > Radio || W->LineTraceSingleByObjectType(H, P, I->GetActorLocation()+FVector(0, 0, 40), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) continue;     // un muro protege
		I->TakeDamage(DanoMax*(1-.85f*D/Radio), FDamageEvent(), GetInstigatorController(), this); if (AGGSoldado* A = Cast<AGGSoldado>(GetInstigator())) if (A != *I && A->IsPlayerControlled() && A->Bando != I->Bando) A->MarcaImpacto = .3f; Tocados++;
	}
	TArray<FOverlapResult> O; W->OverlapMultiByObjectType(O, P, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(Radio));
	for (const FOverlapResult& R : O) if (UPrimitiveComponent* C = R.GetComponent()) if (C != Bola && C->IsSimulatingPhysics()) C->AddRadialImpulse(P, Radio, 900, RIF_Linear, true);
	AGGEfecto::Crea(W, P, 40, 260, .28f, FLinearColor(30, 13, 3), .95f, 400000);
	for (int32 i = 0; i < 9; i++) { const FVector D = FMath::VRand(); AGGEfecto::Crea(W, P+D*FVector(110, 110, 50), 50, FMath::FRandRange(130.f, 230.f), FMath::FRandRange(1.1f, 2.2f), FLinearColor(.10f, .09f, .08f), .55f, 0, D*FVector(110, 110, 40)+FVector(0, 0, 90)); }
	UGameplayStatics::PlaySoundAtLocation(W, LoadObject<USoundBase>(nullptr, TEXT("/Game/Sonidos/explosion.explosion")), P);
	UE_LOG(LogTemp, Warning, TEXT("GG EXPLOSION en %s soldados alcanzados %d"), *P.ToCompactString(), Tocados); Destroy();
}

AGGEfecto::AGGEfecto()
{
	PrimaryActorTick.bCanEverTick = true; Esfera = CreateDefaultSubobject<UStaticMeshComponent>("Esfera"); RootComponent = Esfera; Esfera->SetCollisionEnabled(ECollisionEnabled::NoCollision); Esfera->SetCastShadow(false);
	Foco = CreateDefaultSubobject<UPointLightComponent>("Foco"); Foco->SetupAttachment(Esfera); Foco->SetCastShadows(false); Foco->SetAttenuationRadius(1500);
}
void AGGEfecto::Crea(UWorld* W, const FVector& P, float A, float B, float D, FLinearColor C, float Opac, float L, const FVector& Der)
{
	AGGEfecto* E = W->SpawnActor<AGGEfecto>(P, FRotator::ZeroRotator); if (!E) return;
	E->Esfera->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"))); E->R0 = A; E->R1 = B; E->Dur = D; E->Op = Opac; E->Luz = L; E->Deriva = Der;
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Efectos/M_Efecto.M_Efecto"))) { E->Mat = UMaterialInstanceDynamic::Create(M, E); E->Mat->SetVectorParameterValue("Color", C); E->Esfera->SetMaterial(0, E->Mat); }
	E->Foco->SetLightColor(FLinearColor(1, .6f, .25f)); E->Tick(0);
}
void AGGEfecto::Tick(float Dt)
{
	Super::Tick(Dt); T += Dt; const float U = T/Dur; if (U >= 1) { Destroy(); return; }
	SetActorScale3D(FVector(FMath::Lerp(R0, R1, 1-FMath::Square(1-U))/50)); AddActorWorldOffset(Deriva*Dt*(1-U)); if (Mat) Mat->SetScalarParameterValue("Opacidad", Op*(1-U)); Foco->SetIntensity(Luz*FMath::Square(1-U));
}

// ---------------------------------------------------------------- partida
AGGModo::AGGModo() { DefaultPawnClass = AGGSoldado::StaticClass(); HUDClass = AGGMarcador::StaticClass(); PlayerControllerClass = AGGControl::StaticClass(); PrimaryActorTick.bCanEverTick = true; }
static const TCHAR* Apodos[] = {TEXT("Vargas"), TEXT("Ortega"), TEXT("Ríos"), TEXT("Salas"), TEXT("Medina"), TEXT("Rojas"), TEXT("Campos"), TEXT("Luna"), TEXT("Navarro"), TEXT("Soto"), TEXT("Paredes"), TEXT("Quiroga"), TEXT("Ibarra"), TEXT("Montes"), TEXT("Duarte"), TEXT("Lobo")};
void AGGModo::InitGame(const FString& Mapa, const FString& Opciones, FString& Error)
{
	Super::InitGame(Mapa, Opciones, Error); bMenu = Mapa.EndsWith(TEXT("Menu")); if (bMenu) DefaultPawnClass = nullptr; FParse::Value(FCommandLine::Get(), TEXT("GGMeta="), Meta); FParse::Value(FCommandLine::Get(), TEXT("GGTiempo="), Tiempo);
	for (TActorIterator<APlayerStart> I(GetWorld()); I; ++I) if (I->PlayerStartTag == "A" || I->PlayerStartTag == "B") { bEquipos = true; Salidas[I->PlayerStartTag == "B"].Add(*I); }
}
FTransform AGGModo::Salida(int32 Bando) const
{	// la salida propia mas despejada
	const TArray<TObjectPtr<APlayerStart>>& L = Salidas[Bando]; const APlayerStart* Mejor = nullptr; float P = -MAX_flt;
	for (const APlayerStart* A : L) { float C = FMath::FRand()*400; for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (!I->Muerto()) { const float D = FVector::Dist(I->GetActorLocation(), A->GetActorLocation()); if (D < 130) C -= 100000; else if (I->Bando != Bando) C += FMath::Min(D, 3000.f)*.3f; } if (C > P) { P = C; Mejor = A; } }
	return Mejor ? FTransform(Mejor->GetActorRotation(), Mejor->GetActorLocation()) : FTransform::Identity;
}
APawn* AGGModo::SpawnDefaultPawnAtTransform_Implementation(AController* C, const FTransform& T)
{
	const UGGPartida* P = UGGPartida::De(this); if (!P || !DefaultPawnClass) return nullptr; const FTransform D = bEquipos ? Salida(P->Bando) : T; AGGSoldado* S = GetWorld()->SpawnActorDeferred<AGGSoldado>(DefaultPawnClass, D, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	S->Bando = P->Bando; S->bMujer = P->bMujer; S->bPrimera = P->bPrimera; S->Nombre = TEXT("Tú"); S->FinishSpawning(D); if (C) C->SetControlRotation(D.Rotator()); return S;
}
void AGGModo::StartPlay()
{
	const UGGPartida* P = UGGPartida::De(this); Rejilla = MakeShared<FGGRejilla>(); if (!bMenu) Rejilla->Construye(GetWorld()); int32 N = 0; const int32 Mio = P ? P->Bando : 0;
	if (!bMenu) for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (I->Nombre.IsEmpty()) { I->Bando = 1-Mio; I->Nombre = Apodos[N++%16]; }
	Super::StartPlay();
	if (bEquipos && P) for (int32 B = 0; B < 2; B++) for (int32 i = 0; i < (B == Mio ? P->D().Aliados : P->D().Enemigos); i++)
	{
		const FTransform T = Salida(B); AGGSoldado* S = GetWorld()->SpawnActorDeferred<AGGSoldado>(AGGSoldado::StaticClass(), T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
		S->Bando = B; S->bMujer = i%2 == 1; S->Nombre = Apodos[N++%16]; S->AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned; S->FinishSpawning(T);
	}
	UE_LOG(LogTemp, Warning, TEXT("GG PARTIDA equipos %d menu %d bando %d dificultad %d salidas %d/%d"), bEquipos, bMenu, Mio, P ? P->Dificultad : -1, Salidas[0].Num(), Salidas[1].Num());
}
void AGGModo::Tick(float Dt)
{
	Super::Tick(Dt); static const bool bInforme = FParse::Param(FCommandLine::Get(), TEXT("GGInforme")); static float TI = 0; static TMap<FString, FVector> Antes;
	if (bInforme && (TI += Dt) > 8)
	{	// para las pruebas: marcador y quien lleva 8 s sin moverse
		TI = 0; int32 Q = 0, V = 0; FString E; for (TActorIterator<AGGEnemigo> I(GetWorld()); I; ++I) if (const AGGSoldado* S = Cast<AGGSoldado>(I->GetPawn())) { if (S->Muerto()) continue; V++; const FVector* A = Antes.Find(S->GetName()); if (A && FVector::Dist(*A, S->GetActorLocation()) < 40) { Q++; E += FString::Printf(TEXT(" %s(%s %.0f,%.0f,%.0f)"), *S->Nombre, *I->Estado(), S->GetActorLocation().X, S->GetActorLocation().Y, S->GetActorLocation().Z); } Antes.Add(S->GetName(), S->GetActorLocation()); }
		UE_LOG(LogTemp, Warning, TEXT("GG INFORME fps %.0f  %.0f s  %d-%d  vivos %d  quietos %d:%s"), GAverageFPS, GetWorld()->GetTimeSeconds(), Puntos[0], Puntos[1], V, Q, *E);
	}
	if (!bEquipos || bFin) return; Tiempo -= Dt; if (Tiempo <= 0 || Puntos[0] >= Meta || Puntos[1] >= Meta) { bFin = true; UE_LOG(LogTemp, Warning, TEXT("GG FIN %d-%d"), Puntos[0], Puntos[1]); }
}
void AGGModo::Baja(const AGGSoldado* De, const AGGSoldado* V, const TCHAR* Arma)
{
	if (bFin) return; Puntos[1-V->Bando]++; FGGAviso A; A.T = GetWorld()->GetTimeSeconds(); A.Autor = De && De != V ? De->Nombre : TEXT(""); A.Muerto = V->Nombre; A.Arma = De == V ? TEXT("se eliminó:") : Arma; A.De = De ? De->Bando : 1-V->Bando; A.Victima = V->Bando; Avisos.Insert(A, 0); if (Avisos.Num() > 6) Avisos.SetNum(6);
}
