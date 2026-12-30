#include "GGSoldado.h"
#include "GGAnim.h"
#include "GGEnemigo.h"
#include "GGMenu.h"
#include "GGObjetos.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DamageEvents.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Sound/SoundBase.h"

AGGSoldado::AGGSoldado()
{
	PrimaryActorTick.bCanEverTick = true; GetCapsuleComponent()->InitCapsuleSize(34, 92); GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	USkeletalMeshComponent* M = GetMesh(); M->SetRelativeLocationAndRotation(FVector(0, 0, -92), FRotator(0, -90, 0)); M->SetCollisionEnabled(ECollisionEnabled::NoCollision); M->SetAnimInstanceClass(UGGAnim::StaticClass()); M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Brazo = CreateDefaultSubobject<USpringArmComponent>("Brazo"); Brazo->SetupAttachment(RootComponent); Brazo->SetRelativeLocation(FVector(0, 0, 58)); Brazo->TargetArmLength = 330; Brazo->SocketOffset = FVector(0, 55, 15); Brazo->bUsePawnControlRotation = true; Brazo->bEnableCameraLag = true; Brazo->CameraLagSpeed = 16;
	Camara = CreateDefaultSubobject<UCameraComponent>("Camara"); Camara->SetupAttachment(Brazo, USpringArmComponent::SocketName);
	Pistola = CreateDefaultSubobject<UPoseableMeshComponent>("Pistola"); Pistola->SetupAttachment(M, "socket_arma"); Pistola->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Granada = CreateDefaultSubobject<USkeletalMeshComponent>("Granada"); Granada->SetupAttachment(M, "socket_granada"); Granada->SetCollisionEnabled(ECollisionEnabled::NoCollision); Granada->SetVisibility(false); Granada->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Cuerpo = CreateDefaultSubobject<UPoseableMeshComponent>("Cuerpo"); Cuerpo->SetupAttachment(M); Cuerpo->SetCollisionEnabled(ECollisionEnabled::NoCollision); Cuerpo->SetCastShadow(false); Cuerpo->SetVisibility(false);
	AIControllerClass = AGGEnemigo::StaticClass(); bUseControllerRotationYaw = false; UCharacterMovementComponent* C = GetCharacterMovement(); C->bOrientRotationToMovement = true; C->RotationRate = FRotator(0, 600, 0); C->MaxWalkSpeed = VelAndar; C->MaxWalkSpeedCrouched = 90; C->SetCrouchedHalfHeight(62);
	C->NavAgentProps.bCanCrouch = true; C->JumpZVelocity = 420; C->AirControl = .3f; C->MaxAcceleration = 1400; C->BrakingDecelerationWalking = 1400; C->bRunPhysicsWithNoController = true;
}
void AGGSoldado::OnConstruction(const FTransform& T) { Super::OnConstruction(T); Viste(); }
UGGAnim* AGGSoldado::Anim() const { return Cast<UGGAnim>(GetMesh()->GetAnimInstance()); }
float AGGSoldado::PitchMira() const { const float L = Primera() ? 65 : 55; return Controller ? FMath::Clamp(FRotator::NormalizeAxis(GetControlRotation().Pitch), -L, L) : 0; }
void AGGSoldado::Suena(const TCHAR* N, float Vol) { UGameplayStatics::PlaySoundAtLocation(this, LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Sonidos/%s.%s"), N, N)), GetActorLocation(), IsPlayerControlled() ? Vol : Vol*FMath::Clamp(1-FVector::Dist(UGameplayStatics::GetPlayerCameraManager(this, 0)->GetCameraLocation(), GetActorLocation())/4500, .15f, .9f)); }

UGGPartida* AGGSoldado::Ajustes() const { return UGGPartida::De(this); }
AGGModo* AGGSoldado::Modo() const { return GetWorld()->GetAuthGameMode<AGGModo>(); }

void AGGSoldado::Viste()
{
	const FString D = bMujer ? TEXT("/Game/Personajes/SoldadoWomen") : TEXT("/Game/Personajes/Soldado"), N = bMujer ? TEXT("SK_SoldadoWomen") : TEXT("SK_Soldado");
	GetMesh()->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *(D/N+TEXT(".")+N)));
	if (USkeletalMesh* P = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Armas/Pistola/SK_Pistola.SK_Pistola"))) Pistola->SetSkinnedAssetAndUpdate(P);
	Granada->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Armas/Granada/SK_Granada.SK_Granada")));
	Cuerpo->SetSkinnedAssetAndUpdate(GetMesh()->GetSkeletalMeshAsset()); bOjo = false; GetMesh()->EmptyOverrideMaterials(); Cuerpo->EmptyOverrideMaterials();
	if (Bando == 1) for (UMeshComponent* C : {(UMeshComponent*)GetMesh(), (UMeshComponent*)Cuerpo}) if (UMaterialInstanceDynamic* U = C->CreateDynamicMaterialInstance(0)) U->SetVectorParameterValue("BaseColorFactor", UGGPartida::Bandos[1].Uniforme);
	if (UGGAnim* A = Anim()) A->CargaClips(D, bMujer ? 1.032f : 1.f);
}
void AGGSoldado::BeginPlay()
{
	Super::BeginPlay(); Viste(); Inicio = GetActorTransform(); Vida = VidaMax; Balas = Cargador;
	if (!IsPlayerControlled())
	{
		Granadas = 1; if (const UGGPartida* P = Ajustes()) DanoEnemigo = P->D().Dano;
	}
	if (IsPlayerControlled() && (FParse::Param(FCommandLine::Get(), TEXT("GGPrueba")) || FParse::Param(FCommandLine::Get(), TEXT("GGPruebaFP")))) TPrueba = 0;
}
void AGGSoldado::SetupPlayerInputComponent(UInputComponent* I)
{
	I->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AGGSoldado::Disparar); I->BindKey(EKeys::R, IE_Pressed, this, &AGGSoldado::Recargar); I->BindKey(EKeys::G, IE_Pressed, this, &AGGSoldado::LanzarGranada);
	I->BindKey(EKeys::SpaceBar, IE_Pressed, this, &AGGSoldado::Saltar); I->BindKey(EKeys::C, IE_Pressed, this, &AGGSoldado::Agachar); I->BindKey(EKeys::Q, IE_Pressed, this, &AGGSoldado::Cambiar); I->BindKey(EKeys::V, IE_Pressed, this, &AGGSoldado::CambiarVista);
}
void AGGSoldado::Saltar() { if (Muerto()) return; if (IsCrouched()) UnCrouch(); else Jump(); }
void AGGSoldado::Agachar() { if (Muerto()) return; if (IsCrouched()) UnCrouch(); else Crouch(); }
void AGGSoldado::Cambiar() { if (Muerto() || bRecargando || bLanzando) return; bMujer = !bMujer; Viste(); bPiezas = false; }

void AGGSoldado::Entrada(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(Controller); if (!PC) return;
	float MX = 0, MY = 0; PC->GetInputMouseDelta(MX, MY); const UGGPartida* Aj = Ajustes(); const float Sens = (bApunta ? .6f : 1.f)*(Aj ? Aj->Sensibilidad/10.f : 1); AddControllerYawInput(MX*Sens); AddControllerPitchInput(MY*Sens*(Aj && Aj->bInvertirY ? 1 : -1));
	Brazo->SetRelativeLocation(FMath::VInterpTo(Brazo->GetRelativeLocation(), FVector(0, 0, Muerto() ? -50 : 58), Dt, 5));
	if (Muerto()) { Brazo->TargetArmLength = FMath::FInterpTo(Brazo->TargetArmLength, 430, Dt, 4); return; }
	auto K = [PC](FKey A) { return PC->IsInputKeyDown(A) ? 1.f : 0.f; }; const FRotationMatrix R(FRotator(0, GetControlRotation().Yaw, 0));
	const FVector D = (R.GetUnitAxis(EAxis::X)*(K(EKeys::W)-K(EKeys::S))+R.GetUnitAxis(EAxis::Y)*(K(EKeys::D)-K(EKeys::A))).GetClampedToMaxSize(1); AddMovementInput(D);
	bApunta = K(EKeys::RightMouseButton) > 0 && !bRecargando && !bLanzando;
	Postura(K(EKeys::LeftShift) > 0 && !D.IsNearlyZero() && (!bPrimera || K(EKeys::W) > 0), Dt);
	Brazo->TargetArmLength = FMath::FInterpTo(Brazo->TargetArmLength, bApunta ? 165 : 330, Dt, 10); Camara->SetFieldOfView(FMath::FInterpTo(Camara->FieldOfView, bApunta ? (bPrimera ? 60 : 65) : (bPrimera ? 92 : 85), Dt, 10));
	Brazo->SocketOffset = FMath::VInterpTo(Brazo->SocketOffset, bApunta ? FVector(0, 62, 12) : FVector(0, 55, 15), Dt, 10);
}

void AGGSoldado::Postura(bool bCorre, float Dt)
{
	const bool bArma = bApunta || Combate > 0, bManos = bRecargando || bLanzando; bCorriendo = bCorre && !bArma && !bManos && !IsCrouched(); UCharacterMovementComponent* C = GetCharacterMovement();
	C->MaxWalkSpeed = bCorriendo ? VelCorrer : bArma || bManos ? VelApuntar : VelAndar;
	const bool bFija = EnCombate() || bLanzando || Primera(); C->bOrientRotationToMovement = !bFija; const FRotator R(0, GetControlRotation().Yaw, 0);
	if (bFija) SetActorRotation(Primera() ? R : FMath::RInterpTo(GetActorRotation(), R, Dt, 14));
}
void AGGSoldado::Orden(const FVector& Dir, bool bMira, bool bCorre, float Dt) { if (Muerto()) return; AddMovementInput(Dir); bApunta = bMira && !bRecargando && !bLanzando; Postura(bCorre, Dt); }

// ---------------------------------------------------------------- primera persona: la camara va en los ojos del cuerpo de verdad
void AGGSoldado::CambiarVista() { if (Muerto()) return; bPrimera = !bPrimera; PonVista(); }
void AGGSoldado::PonVista()
{	// el cuerpo entero queda oculto pero sigue dando sombra; se ve una copia sin cabeza
	const bool P = Primera(); if (P == bVistaPrimera) return; bVistaPrimera = P; bOjo = false; MiraP = 0;
	GetMesh()->bCastHiddenShadow = P; GetMesh()->SetHiddenInGame(P); GetMesh()->MarkRenderStateDirty(); Cuerpo->SetVisibility(P); if (!P) Pistola->SetRelativeRotation(FRotator::ZeroRotator);
	if (APlayerController* PC = Cast<APlayerController>(Controller)) if (PC->PlayerCameraManager) { PC->PlayerCameraManager->ViewPitchMin = P ? -65 : -89; PC->PlayerCameraManager->ViewPitchMax = P ? 65 : 89; }
}
void AGGSoldado::CalcCamera(float Dt, FMinimalViewInfo& Vista)
{
	Super::CalcCamera(Dt, Vista); PonVista(); if (!Primera()) return;
	const FRotator R = GetControlRotation(); const FQuat Q = R.Quaternion(), Giro(FRotator(0, R.Yaw, 0)); const FVector Pies = GetActorLocation()-FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	Cuerpo->CopyPoseFromSkeletalComponent(GetMesh()); Cuerpo->SetBoneScaleByName("head", FVector(.001f), EBoneSpaces::ComponentSpace); Cuerpo->RefreshBoneTransforms();
	const FVector L = Giro.UnrotateVector(GetMesh()->GetBoneLocation("head")+Q.RotateVector(FVector(9, 0, 9))-Pies); OjoLocal = bOjo ? FMath::VInterpTo(OjoLocal, L, Dt, 22) : L; bOjo = true;
	FVector P = Pies+Giro.RotateVector(OjoLocal); const FVector Eje(GetActorLocation().X, GetActorLocation().Y, P.Z); FHitResult H; FCollisionQueryParams Par; Par.AddIgnoredActor(this);
	FCollisionObjectQueryParams T; T.AddObjectTypesToQuery(ECC_WorldStatic); T.AddObjectTypesToQuery(ECC_PhysicsBody); if (GetWorld()->SweepSingleByObjectType(H, Eje, P, FQuat::Identity, T, FCollisionShape::MakeSphere(7), Par)) P = H.Location;
	MiraP = FMath::FInterpTo(MiraP, bApunta ? 1 : 0, Dt, 14); const float A = FMath::SmoothStep(0.f, 1.f, MiraP); Pistola->SetRelativeRotation(FRotator::ZeroRotator);
	if (A > .001f)
	{	// al apuntar, el arma se alinea con la vista y el ojo baja a la linea de miras (el canon es +Y en la pistola)
		const FQuat Recta = Q*FRotator(Corredera*3.5f, 0, 0).Quaternion()*FRotator(0, -90, 0).Quaternion(); Pistola->SetWorldRotation(FQuat::Slerp(Pistola->GetComponentQuat(), Recta, A));
		P = FMath::Lerp(P, Pistola->GetComponentLocation()+Q.RotateVector(FVector(-24, 0, 8.35f)), A);
	}
	Vista.Location = P; Vista.Rotation = R; Vista.PerspectiveNearClipPlane = 3;
}
void AGGSoldado::Ojo(FVector& O, FRotator& R) const { if (const APlayerController* PC = Cast<APlayerController>(Controller)) PC->GetPlayerViewPoint(O, R); else GetActorEyesViewPoint(O, R); }

void AGGSoldado::Disparar() { FVector O; FRotator R; Ojo(O, R); Tiro(O, R.Vector()); }
void AGGSoldado::DisparaHacia(const FVector& Dir) { Tiro(GetActorLocation()+FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-22), Dir); }
void AGGSoldado::Tiro(const FVector& O, const FVector& Dir)
{
	if (Muerto() || bRecargando || bLanzando || Espera > 0) return;
	Combate = 1.6f; if (Balas <= 0) { Suena(TEXT("vacio")); Espera = .25f; return; }
	Balas--; Espera = .17f; Corredera = 1; if (UGGAnim* A = Anim()) A->Accion("disparar", .02f, .12f); Suena(TEXT("disparo"));
	AGGEfecto::Crea(GetWorld(), Pistola->GetComponentTransform().TransformPosition(FVector(0, 15.5f, 6.5f)), 2, 6, .06f, FLinearColor(40, 20, 6), .9f, 25000);
	AddControllerPitchInput(-.35f); AddControllerYawInput(FMath::FRandRange(-.15f, .15f));
	AGGEnemigo::Ruido(GetWorld(), GetActorLocation(), 1500, Bando);
	const FVector A = O+Dir*(FMath::Max(0.f, FVector::DotProduct(GetActorLocation()-O, Dir))+(bPrimera ? 0 : 30)); FHitResult H; FCollisionQueryParams Q; Q.AddIgnoredActor(this);
	FCollisionObjectQueryParams T; T.AddObjectTypesToQuery(ECC_WorldStatic); T.AddObjectTypesToQuery(ECC_WorldDynamic); T.AddObjectTypesToQuery(ECC_PhysicsBody); T.AddObjectTypesToQuery(ECC_Pawn);
	if (!GetWorld()->LineTraceSingleByObjectType(H, A, A+Dir*15000, T, Q)) return;
	if (AGGSoldado* S = Cast<AGGSoldado>(H.GetActor()))
	{
		if (S->Muerto() || !Hostil(S)) return; const bool bCabeza = H.ImpactPoint.Z > S->GetActorLocation().Z+S->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-32;
		S->TakeDamage(IsPlayerControlled() ? Dano*(bCabeza ? 2.5f : 1) : S->IsPlayerControlled() ? DanoEnemigo : 15, FDamageEvent(), Controller, this); MarcaImpacto = .22f; if (IsPlayerControlled() || S->IsPlayerControlled()) Suena(TEXT("impacto"), .7f); AGGEfecto::Crea(GetWorld(), H.ImpactPoint, 3, 11, .18f, FLinearColor(.35f, .02f, .02f), .7f, 0);
	}
	else
	{
		if (UPrimitiveComponent* C = H.GetComponent()) if (C->IsSimulatingPhysics()) C->AddImpulseAtLocation(Dir*9000, H.ImpactPoint);
		AGGEfecto::Crea(GetWorld(), H.ImpactPoint, 2, 9, .25f, FLinearColor(.5f, .45f, .38f), .7f, 0, H.ImpactNormal*60);
	}
}
void AGGSoldado::Recargar()
{
	if (Muerto() || bRecargando || bLanzando || Balas >= Cargador || Reserva <= 0) return;
	bRecargando = true; if (UGGAnim* A = Anim()) A->Accion("recargar", .12f, .25f); Suena(TEXT("recarga"));
}
void AGGSoldado::LanzarGranada()
{
	if (Muerto() || bRecargando || bLanzando || Granadas <= 0) return;
	bLanzando = true; bSoltada = false; if (UGGAnim* A = Anim()) A->Accion("lanzar_granada", .12f, .30f);
	if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Armas/Granada/Animaciones/A_lanzar.A_lanzar"))) Granada->PlayAnimation(A, false);
}
void AGGSoldado::SueltaGranada()
{
	bSoltada = true; Granadas--; Granada->SetVisibility(false); FActorSpawnParameters P; P.Owner = this; P.Instigator = this; P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FTransform T = Granada->GetComponentTransform(); if (AGGGranada* G = GetWorld()->SpawnActor<AGGGranada>(T.GetLocation(), T.Rotator(), P)) {
		FVector V = GetControlRotation().Vector()*1250+FVector(0, 0, 380)+GetVelocity()*.6f;
		if (bObjetivo) { const FVector D = Objetivo-T.GetLocation(); const float S = FMath::Clamp(D.Size2D()/950, .7f, 1.5f); V = D/S; V.Z += 490*S; V.X *= 1.06f; V.Y *= 1.06f; bObjetivo = false; }      // tiro parabolico
		G->Lanza(V);
	}
}

void AGGSoldado::GranadaA(const FVector& P) { UE_LOG(LogTemp, Warning, TEXT("GG GRANADA de %s a %s"), *GetName(), *P.ToCompactString()); LanzarGranada(); bObjetivo = bLanzando; Objetivo = P; }

void AGGSoldado::PiezasPistola(float Dt)
{	// la corredera retrocede en cada disparo, se queda atras sin balas y el cargador sale al recargar
	if (!Pistola->GetSkinnedAsset() || Pistola->GetBoneIndex("corredera") == INDEX_NONE) return;
	if (!bPiezas) { Pistola->ResetBoneTransformByName("corredera"); Corredera0 = Pistola->GetBoneLocationByName("corredera", EBoneSpaces::ComponentSpace); bPiezas = true; }
	Corredera = FMath::FInterpConstantTo(Corredera, 0, Dt, 11); float A = Balas > 0 ? Corredera : 1; const float T = bRecargando && Anim() ? Anim()->TiempoAccion("recargar") : -1;
	if (T > 1.84f) A = T < 1.95f ? FMath::Max(A, (T-1.84f)/.11f) : FMath::Clamp(1-(T-2.0f)/.06f, 0.f, 1.f);
	Pistola->SetBoneLocationByName("corredera", Corredera0+FVector(0, -2.6f*A, 0), EBoneSpaces::ComponentSpace); Pistola->SetBoneScaleByName("cargador", T > .42f && T < 1.40f ? FVector(.001f) : FVector(1), EBoneSpaces::ComponentSpace);
}

void AGGSoldado::Tick(float Dt)
{
	Super::Tick(Dt); if (TPrueba >= 0) { static const bool bFP = FParse::Param(FCommandLine::Get(), TEXT("GGPruebaFP")); if (bFP) PruebaPrimera(Dt); else Prueba(Dt); }
	Herido = FMath::Max(0.f, Herido-Dt*1.4f); TSinDano += Dt; if (IsPlayerControlled() && !Muerto() && TSinDano > 5) Vida = FMath::Min(VidaMax, Vida+14*Dt);      // se recupera a cubierto

	Entrada(Dt); Espera = FMath::Max(0.f, Espera-Dt); MarcaImpacto = FMath::Max(0.f, MarcaImpacto-Dt); if (!bApunta) Combate = FMath::Max(0.f, Combate-Dt); else Combate = .15f;
	UGGAnim* A = Anim(); if (!A) return;
	if (bRecargando) { const float T = A->TiempoAccion("recargar"); if (T < 0 || T >= 2.1f) { const int32 N = FMath::Min(Cargador-Balas, Reserva); Balas += N; Reserva -= N; bRecargando = false; } }
	if (bLanzando) { const float T = A->TiempoAccion("lanzar_granada"); if (!bSoltada) { Granada->SetVisibility(T >= .35f); if (T >= 1.05f) SueltaGranada(); } if (T < 0) { bLanzando = false; Granada->SetVisibility(false); } }
	PiezasPistola(Dt);
	if (Muerto())
	{
		TMuerte += Dt;
		if (!bArmaCaida && TMuerte > .75f)
		{
			bArmaCaida = true; const FTransform T = Pistola->GetComponentTransform(); Pistola->SetVisibility(false);
			if (AStaticMeshActor* P = GetWorld()->SpawnActor<AStaticMeshActor>(T.GetLocation(), T.Rotator())) { UStaticMeshComponent* C = P->GetStaticMeshComponent(); C->SetMobility(EComponentMobility::Movable); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Armas/Pistola/SM_Pistola.SM_Pistola"))); C->SetCollisionProfileName("PhysicsActor"); C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); C->SetSimulatePhysics(true); P->SetLifeSpan(8); }
		}
		if (IsPlayerControlled()) { if (TMuerte > 4.5f) Reaparecer(); }
		else if (Modo() && Modo()->bEquipos) { if (TMuerte > 6) Reaparecer(); }
		else if (TMuerte > 14) { const APawn* J = UGameplayStatics::GetPlayerPawn(this, 0); if (!J || FVector::Dist(J->GetActorLocation(), Inicio.GetLocation()) > 1300) Reaparecer(); }      // no aparece encima del jugador
	}
}
float AGGSoldado::TakeDamage(float D, const FDamageEvent& E, AController* Quien, AActor* Causa)
{
	AGGSoldado* Autor = Quien ? Cast<AGGSoldado>(Quien->GetPawn()) : nullptr; if (Muerto() || (Modo() && Modo()->bFin) || (Autor && Autor != this && !Hostil(Autor))) return 0;      // sin fuego amigo
	TSinDano = 0; Herido = 1; HeridoDe = Causa ? Causa->GetActorLocation() : GetActorLocation(); if (AGGEnemigo* E2 = Cast<AGGEnemigo>(Controller)) if (Quien && Quien->GetPawn()) E2->Avisa(Quien->GetPawn()->GetActorLocation(), 14);
	Super::TakeDamage(D, E, Quien, Causa); Vida = FMath::Max(0.f, Vida-D);
	if (Vida <= 0) { UltimoAgresor = Autor && Autor != this ? Autor->Nombre : TEXT(""); if (Autor && Autor != this) Autor->Bajas++; Muertes++; if (Modo()) Modo()->Baja(Autor, this, Causa && Causa->IsA<AGGGranada>() ? TEXT("[granada]") : TEXT("[pistola]")); Morir(); }
	else if (!bRecargando && !bLanzando) if (UGGAnim* A = Anim()) A->Accion("impacto", .04f, .2f);
	return D;
}
void AGGSoldado::Morir()
{
	bApunta = bRecargando = bLanzando = bArmaCaida = false; Combate = 0; TMuerte = 0; Granada->SetVisibility(false); if (IsCrouched()) UnCrouch(); GetCharacterMovement()->StopMovementImmediately(); GetCharacterMovement()->DisableMovement();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); if (UGGAnim* A = Anim()) A->Muere(); UE_LOG(LogTemp, Warning, TEXT("GG MUERE %s"), *GetName());
}
void AGGSoldado::Reaparecer()
{
	Vida = VidaMax; Balas = Cargador; if (IsPlayerControlled()) { Reserva = 90; Granadas = 5; } else Granadas = 1; Herido = 0; bObjetivo = false; if (Modo() && Modo()->bEquipos) Inicio = Modo()->Salida(Bando); if (Controller) Controller->SetControlRotation(Inicio.Rotator());
	SetActorTransform(Inicio, false, nullptr, ETeleportType::TeleportPhysics); GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking); Pistola->SetVisibility(true); if (UGGAnim* A = Anim()) A->Revive(); UE_LOG(LogTemp, Warning, TEXT("GG REAPARECE %s"), *GetName());
}

// ---------------------------------------------------------------- prueba automatica: -GGPrueba pulsa las teclas de verdad y anota el resultado
void AGGSoldado::Prueba(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(Controller); if (!PC) return; TPrueba += Dt;
	auto Tecla = [PC](FKey K, bool b) { PC->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), K, b ? IE_Pressed : IE_Released, FPlatformTime::Cycles64())); };
	auto Mira = [&]() { AGGSoldado* B = nullptr; for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (*I != this && !I->Muerto() && (!B || GetDistanceTo(*I) < GetDistanceTo(B))) B = *I; if (B) PC->SetControlRotation((B->GetActorLocation()+FVector(0, 0, 25)-Camara->GetComponentLocation()).Rotation()); };
	struct FPaso { float T; const TCHAR* Nota; TFunction<void()> F; };
	const FPaso Pasos[] = {
		{ .5f, TEXT("andar"), [&] { Tecla(EKeys::W, true); }}, {1.8f, TEXT("correr"), [&] { Tecla(EKeys::LeftShift, true); }}, {2.8f, TEXT("saltar corriendo"), [&] { Tecla(EKeys::SpaceBar, true); Tecla(EKeys::SpaceBar, false); }},
		{3.9f, TEXT("parar"), [&] { Tecla(EKeys::W, false); Tecla(EKeys::LeftShift, false); }}, {4.5f, TEXT("apuntar"), [&] { Tecla(EKeys::RightMouseButton, true); Mira(); }}, {5.0f, TEXT("afinar"), [&] { Mira(); }},
		{5.4f, TEXT("disparo 1"), [&] { Mira(); Tecla(EKeys::LeftMouseButton, true); Tecla(EKeys::LeftMouseButton, false); }}, {5.8f, TEXT("disparo 2"), [&] { Mira(); Tecla(EKeys::LeftMouseButton, true); Tecla(EKeys::LeftMouseButton, false); }},
		{6.2f, TEXT("disparo 3"), [&] { Mira(); Tecla(EKeys::LeftMouseButton, true); Tecla(EKeys::LeftMouseButton, false); }}, {6.6f, TEXT("disparo 4"), [&] { Mira(); Tecla(EKeys::LeftMouseButton, true); Tecla(EKeys::LeftMouseButton, false); }},
		{7.2f, TEXT("lateral apuntando"), [&] { Tecla(EKeys::D, true); }}, {8.2f, TEXT("atras apuntando"), [&] { Tecla(EKeys::D, false); Tecla(EKeys::S, true); }}, {9.0f, TEXT("recargar"), [&] { Tecla(EKeys::S, false); Tecla(EKeys::RightMouseButton, false); Tecla(EKeys::R, true); Tecla(EKeys::R, false); }},
		{9.4f, TEXT("vista frontal de la recarga"), [&] { PC->SetControlRotation(FRotator(-6, GetActorRotation().Yaw+155, 0)); }}, {11.8f, TEXT("granada"), [&] { Mira(); PC->SetControlRotation(PC->GetControlRotation()+FRotator(4, 0, 0)); Tecla(EKeys::G, true); Tecla(EKeys::G, false); }}, {16.2f, TEXT("agacharse"), [&] { Tecla(EKeys::C, true); Tecla(EKeys::C, false); }}, {17.0f, TEXT("andar agachado"), [&] { Tecla(EKeys::W, true); }},
		{18.0f, TEXT("levantarse y cambiar a la soldado"), [&] { Tecla(EKeys::W, false); Tecla(EKeys::C, true); Tecla(EKeys::C, false); Tecla(EKeys::Q, true); Tecla(EKeys::Q, false); PC->SetControlRotation(FRotator(-8, GetActorRotation().Yaw+150, 0)); }},
		{19.0f, TEXT("soldado: apuntar"), [&] { Tecla(EKeys::RightMouseButton, true); }}, {19.5f, TEXT("mirar arriba"), [&] { PC->SetControlRotation(FRotator(35, GetControlRotation().Yaw, 0)); }}, {20.1f, TEXT("mirar abajo"), [&] { PC->SetControlRotation(FRotator(-35, GetControlRotation().Yaw, 0)); }}, {20.8f, TEXT("morir"), [&] { PC->SetControlRotation(FRotator(-15, GetControlRotation().Yaw+90, 0)); Tecla(EKeys::RightMouseButton, false); TakeDamage(999, FDamageEvent(), nullptr, nullptr); }}, {25.8f, TEXT("fin"), [&] { Tecla(EKeys::W, true); }} };
	if (PasoPrueba < UE_ARRAY_COUNT(Pasos) && TPrueba >= Pasos[PasoPrueba].T)
	{
		const FPaso& P = Pasos[PasoPrueba++]; const UGGAnim* A = Anim();
		UE_LOG(LogTemp, Warning, TEXT("GG t=%.2f ANTES DE [%s]: pos %s vel %.0f balas %d/%d granadas %d bajas %d vida %.0f agachado %d aire %d | %s"), TPrueba, P.Nota, *GetActorLocation().ToCompactString(), GetVelocity().Size2D(), Balas, Reserva, Granadas, Bajas, Vida, IsCrouched(), GetCharacterMovement()->IsFalling(), A ? *A->Resumen() : TEXT("-")); P.F();
	}
}

// -GGPruebaFP: primera persona contra los enemigos de verdad
void AGGSoldado::PruebaPrimera(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(Controller); if (!PC) return; TPrueba += Dt;
	auto Tecla = [PC](FKey K, bool b) { PC->InputKey(FInputKeyEventArgs(nullptr, FInputDeviceId::CreateFromInternalId(0), K, b ? IE_Pressed : IE_Released, FPlatformTime::Cycles64())); };
	auto Pulsa = [&](FKey K) { Tecla(K, true); Tecla(K, false); }; auto Mira = [&](float P, float Y) { PC->SetControlRotation(FRotator(P, Y, 0)); };
	struct FPaso { float T; const TCHAR* Nota; TFunction<void()> F; };
	const FPaso Pasos[] = {
		{ .4f, TEXT("primera persona"), [&] { Pulsa(EKeys::V); }}, {1.2f, TEXT("mirar abajo"), [&] { Mira(-60, 0); }}, {1.8f, TEXT("mirar arriba"), [&] { Mira(45, 0); }}, {2.4f, TEXT("andar"), [&] { Mira(0, 0); Tecla(EKeys::W, true); }},
		{3.2f, TEXT("correr"), [&] { Tecla(EKeys::LeftShift, true); }}, {4.4f, TEXT("apuntar"), [&] { Tecla(EKeys::W, false); Tecla(EKeys::LeftShift, false); Tecla(EKeys::RightMouseButton, true); }}, {5.2f, TEXT("disparar"), [&] { Pulsa(EKeys::LeftMouseButton); }},
		{5.7f, TEXT("recargar"), [&] { Tecla(EKeys::RightMouseButton, false); Pulsa(EKeys::R); }}, {8.2f, TEXT("agacharse"), [&] { Pulsa(EKeys::C); }}, {9.0f, TEXT("levantarse y granada"), [&] { Pulsa(EKeys::C); Pulsa(EKeys::G); }},
		{11.2f, TEXT("cambiar a la soldado"), [&] { Pulsa(EKeys::Q); }}, {11.8f, TEXT("la soldado apunta"), [&] { Tecla(EKeys::RightMouseButton, true); }}, {12.6f, TEXT("combate"), [&] { }}, {30.f, TEXT("tercera persona"), [&] { Tecla(EKeys::RightMouseButton, false); Pulsa(EKeys::V); }}, {31.f, TEXT("esconderse"), [&] { if (Muerto()) Reaparecer(); Vida = VidaMax; SetActorLocation(FVector(-965, 750, 95), false, nullptr, ETeleportType::TeleportPhysics); if (!IsCrouched()) Pulsa(EKeys::C); Pulsa(EKeys::LeftMouseButton); }},
		{36.f, TEXT("asomarse; enemigos casi sin balas"), [&] { if (IsCrouched()) Pulsa(EKeys::C); for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) if (*I != this) I->Balas = 2; }}, {39.f, TEXT("esconderse otra vez"), [&] { if (!Muerto()) Vida = VidaMax; if (!IsCrouched()) Pulsa(EKeys::C); }}, {60.f, TEXT("fin"), [&] { }} };
	if (PasoPrueba < UE_ARRAY_COUNT(Pasos) && TPrueba >= Pasos[PasoPrueba].T) { const FPaso& P = Pasos[PasoPrueba++]; UE_LOG(LogTemp, Warning, TEXT("GG FP t=%.2f [%s] pos %s balas %d vida %.0f bajas %d"), TPrueba, P.Nota, *GetActorLocation().ToCompactString(), Balas, Vida, Bajas); P.F(); }
	if (TPrueba > 12.6f && TPrueba < 22 && !Muerto())
	{	// dispara al enemigo visible mas cercano
		AGGSoldado* B = nullptr; FVector O; FRotator R; Ojo(O, R); for (TActorIterator<AGGSoldado> I(GetWorld()); I; ++I) { FHitResult H; if (*I != this && !I->Muerto() && !GetWorld()->LineTraceSingleByObjectType(H, O, I->GetActorLocation()+FVector(0, 0, 20), FCollisionObjectQueryParams(ECC_WorldStatic)) && (!B || GetDistanceTo(*I) < GetDistanceTo(B))) B = *I; }
		if (B) { PC->SetControlRotation((B->GetActorLocation()+FVector(0, 0, 20)-O).Rotation()); if (Espera <= 0 && FMath::Fmod(TPrueba, .5f) < Dt) Pulsa(EKeys::LeftMouseButton); } if (!Balas) Pulsa(EKeys::R);
	}
	static float Nota = 0; if ((Nota += Dt) > 1.5f) { Nota = 0; FString E; for (TActorIterator<AGGEnemigo> I(GetWorld()); I; ++I) if (const AGGSoldado* S = Cast<AGGSoldado>(I->GetPawn())) E += FString::Printf(TEXT("%s %.0f,%.0f v%.0f b%d | "), S->Muerto() ? TEXT("muerto") : *I->Estado(), S->GetActorLocation().X, S->GetActorLocation().Y, S->Vida, S->Balas); UE_LOG(LogTemp, Warning, TEXT("GG IA t=%.1f vida %.0f bajas %d: %s"), TPrueba, Vida, Bajas, *E); }
}
