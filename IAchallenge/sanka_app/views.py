# sanka_app/views.py
import os
import json
import uuid
import hashlib
import requests
from dotenv import load_dotenv
from django.db import models
from django.conf import settings
from django.http import JsonResponse, HttpResponse, StreamingHttpResponse, FileResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User

from sanka_app.models import (
    KnowledgeNode, KnowledgeLink, Profile, Conversation, Message,
    Document, DocumentVersion, DocumentAnnotation, DocumentProcessing,
    MediaResource, Notification, ActivityLog
)

# Import des agents depuis le package
from sanka_app.agents import (
    run_coordinator_agent,
    run_collector_agent,
    run_structurer_agent,
    run_analyst_agent,
    run_vocal_agent,
    run_exploitation_agent
)

# =====================================================================
# CONFIGURATION GEMINI
# =====================================================================

_google_client = None
_client_initialized = False

def get_ai_client():
    global _google_client, _client_initialized
    if not _client_initialized:
        try:
            load_dotenv()
        except Exception:
            pass
        try:
            from google import genai
            key = os.environ.get("GEMINI_API_KEY")
            if key and key != "MY_GEMINI_API_KEY" and key.strip() != "":
                _google_client = genai.Client(api_key=key)
                print("Successfully lazy-initialized GoogleGenAI SDK.")
            else:
                print("No valid GEMINI_API_KEY env variable found. Using simulated responses.")
        except ImportError:
            print("google-genai python package is not installed. Using simulated responses.")
        _client_initialized = True
    return _google_client


# =====================================================================
# AUTHENTICATION VIEWS
# =====================================================================

@csrf_exempt
def register(request):
    """Register a new user with profile"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")
    full_name = data.get("fullName", username)
    country = data.get("country")
    region = data.get("region")
    ethnolinguistic_group = data.get("ethnolinguisticGroup")
    
    if not username or not email or not password:
        return JsonResponse({"error": "Username, email and password required"}, status=400)
    
    if User.objects.filter(username=username).exists():
        return JsonResponse({"error": "Username already exists"}, status=400)
    
    if User.objects.filter(email=email).exists():
        return JsonResponse({"error": "Email already exists"}, status=400)
    
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password
    )
    
    profile = Profile.objects.create(
        user=user,
        full_name=full_name,
        country=country,
        region=region,
        ethnolinguistic_group=ethnolinguistic_group,
        role="contributor",
        rank="Apprenti"
    )
    
    return JsonResponse({
        "success": True,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "profile": profile.to_dict()
        }
    }, status=201)


@csrf_exempt
def login_view(request):
    """Login user"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    username = data.get("username")
    password = data.get("password")
    
    if not username or not password:
        return JsonResponse({"error": "Username and password required"}, status=400)
    
    user = authenticate(request, username=username, password=password)
    
    if user is None:
        return JsonResponse({"error": "Invalid credentials"}, status=401)
    
    login(request, user)
    
    try:
        profile = Profile.objects.get(user=user)
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
    return JsonResponse({
        "success": True,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "profile": profile.to_dict()
        }
    })


def logout_view(request):
    """Logout user"""
    logout(request)
    return JsonResponse({"success": True})


def current_user(request):
    """Get current authenticated user"""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
    return JsonResponse({
        "user": {
            "id": request.user.id,
            "username": request.user.username,
            "email": request.user.email,
            "profile": profile.to_dict()
        }
    })


# =====================================================================
# PROFILE VIEWS
# =====================================================================

def get_profile(request, user_id):
    """Get user profile"""
    try:
        user = User.objects.get(id=user_id)
        profile = Profile.objects.get(user=user)
    except (User.DoesNotExist, Profile.DoesNotExist):
        return JsonResponse({"error": "User not found"}, status=404)
    
    return JsonResponse({"profile": profile.to_dict()})


@csrf_exempt
def update_profile(request):
    """Update current user profile"""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    if request.method not in ["PUT", "PATCH"]:
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
    # Update fields
    if "fullName" in data:
        profile.full_name = data["fullName"]
    if "avatar" in data:
        profile.avatar = data["avatar"]
    if "country" in data:
        profile.country = data["country"]
    if "region" in data:
        profile.region = data["region"]
    if "ethnolinguisticGroup" in data:
        profile.ethnolinguistic_group = data["ethnolinguisticGroup"]
    if "bio" in data:
        profile.bio = data["bio"]
    if "role" in data:
        profile.role = data["role"]
    
    profile.save()
    
    return JsonResponse({
        "success": True,
        "profile": profile.to_dict()
    })


def get_top_contributors(request):
    """Get top contributors by wisdom points"""
    limit = int(request.GET.get("limit", 10))
    profiles = Profile.objects.order_by("-wisdom_points")[:limit]
    
    return JsonResponse({
        "contributors": [p.to_dict() for p in profiles]
    })


# =====================================================================
# KNOWLEDGE NODE VIEWS
# =====================================================================

def list_nodes(request):
    """Retrieve all nodes and links in the database."""
    nodes = [n.to_dict() for n in KnowledgeNode.objects.all()]
    links = [l.to_dict() for l in KnowledgeLink.objects.all()]
    return JsonResponse({
        "nodes": nodes,
        "links": links
    })


def get_node(request, node_id):
    """Get a single knowledge node by ID"""
    try:
        node = KnowledgeNode.objects.get(node_id=node_id)
        node.views_count += 1
        node.save()
        return JsonResponse({"node": node.to_dict()})
    except KnowledgeNode.DoesNotExist:
        return JsonResponse({"error": "Node not found"}, status=404)


@csrf_exempt
def reset_nodes(request):
    """Clear and re-seed database with default elements."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    from sanka_app.seeds import seed_database
    try:
        seed_database()
        return JsonResponse({"success": True, "message": "Database re-seeded."})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)


@csrf_exempt
def link_nodes(request):
    """Formulate a semantic connection between two existing nodes."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    source = data.get("source")
    target = data.get("target")
    relation_type = data.get("type")
    description = data.get("description", "")
    strength = data.get("strength", 50)
    
    if not source or not target or not relation_type:
        return JsonResponse({"error": "Source, target, and relation type are required"}, status=400)
    
    try:
        source_node = KnowledgeNode.objects.get(node_id=source)
        target_node = KnowledgeNode.objects.get(node_id=target)
    except KnowledgeNode.DoesNotExist:
        return JsonResponse({"error": "Source or target node not found"}, status=404)
    
    # Check if link already exists
    existing_link = KnowledgeLink.objects.filter(
        source_node=source_node,
        target_node=target_node,
        relation_type=relation_type
    ).first()
    
    if existing_link:
        return JsonResponse({"error": "Link already exists"}, status=409)
    
    created_by = None
    if request.user.is_authenticated:
        try:
            created_by = Profile.objects.get(user=request.user)
        except Profile.DoesNotExist:
            pass
    
    link = KnowledgeLink.objects.create(
        source_node=source_node,
        target_node=target_node,
        relation_type=relation_type,
        description=description,
        strength=strength,
        created_by=created_by
    )
    return JsonResponse({"success": True, "link": link.to_dict()})


@csrf_exempt
def collect_node(request):
    """Ingest raw content, clean it, structure it via modular agents, and save to DB."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    raw_content = data.get("rawContent")
    if not raw_content or raw_content.strip() == "":
        return JsonResponse({"error": "Le contenu textuel brut à analyser est obligatoire."}, status=400)
    
    client = get_ai_client()
    
    try:
        # Get contributor
        contributor = None
        if request.user.is_authenticated:
            try:
                contributor = Profile.objects.get(user=request.user)
            except Profile.DoesNotExist:
                pass
        
        # 1. Run Collector Agent
        cleaned_result = run_collector_agent(
            client,
            raw_content,
            {
                "language": data.get("language"),
                "source": data.get("source")
            }
        )
        
        # 2. Run Structurer Agent
        finalized_node_data = run_structurer_agent(
            client,
            cleaned_result,
            {
                "title": data.get("title"),
                "category": data.get("category"),
                "theme": data.get("theme"),
                "region": data.get("region"),
                "country": data.get("country"),
                "ethnolinguisticGroup": data.get("ethnolinguisticGroup"),
                "period": data.get("period"),
                "consent": data.get("consent"),
                "speakerAge": data.get("speakerAge"),
                "speakerGender": data.get("speakerGender"),
                "source": data.get("source")
            }
        )
        
        # Generate ID if not provided
        node_id = finalized_node_data.get("id") or f"savoir_{uuid.uuid4().hex[:12]}"
        
        # Save structured node to DB
        node = KnowledgeNode.objects.create(
            node_id=node_id,
            title=finalized_node_data["title"],
            category=finalized_node_data["category"],
            theme=finalized_node_data["theme"],
            description=finalized_node_data["description"],
            raw_content=cleaned_result.get("cleanedText", raw_content),
            translated_content=finalized_node_data.get("translatedContent", ""),
            language=finalized_node_data["language"],
            region=finalized_node_data["region"],
            country=finalized_node_data["country"],
            ethnolinguistic_group=finalized_node_data["ethnolinguisticGroup"],
            period=finalized_node_data["period"],
            reliability_score=finalized_node_data["reliabilityScore"],
            source=finalized_node_data["source"],
            source_type=finalized_node_data["sourceType"],
            consent_provided=finalized_node_data["consentProvided"],
            speaker_profile={
                "age": finalized_node_data.get("speakerProfile", {}).get("age", ""),
                "gender": finalized_node_data.get("speakerProfile", {}).get("gender", ""),
                "role": finalized_node_data.get("speakerProfile", {}).get("role", "")
            },
            contributor=contributor
        )
        
        # Auto-link with existing items
        potential_match = KnowledgeNode.objects.filter(
            ~models.Q(node_id=node_id) & 
            (models.Q(theme=node.theme) | models.Q(country=node.country))
        ).first()
        
        if potential_match:
            desc = "Rapproché sémantiquement par l'IA sur la base du paramètre: "
            if potential_match.theme == node.theme:
                desc += f"Thème ({node.theme})"
            else:
                desc += f"Géographie ({node.country})"
            
            KnowledgeLink.objects.create(
                source_node=node,
                target_node=potential_match,
                relation_type="auto_semantic_connection",
                description=desc,
                strength=70
            )
        
        # Log activity
        ActivityLog.objects.create(
            agent_name="Collecteur Principal",
            agent_role="Ingestion",
            action="synthesis",
            description=f"Collecte du savoir: {node.title}",
            status="success"
        )
        
        return JsonResponse({
            "success": True,
            "node": node.to_dict(),
            "cleanedData": cleaned_result,
            "structuredData": finalized_node_data
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": "Erreur lors du traitement multi-agents: " + str(e)}, status=500)


@csrf_exempt
def like_node(request, node_id):
    """Like a knowledge node"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        node = KnowledgeNode.objects.get(node_id=node_id)
        node.likes_count += 1
        node.save()
        return JsonResponse({"success": True, "likes": node.likes_count})
    except KnowledgeNode.DoesNotExist:
        return JsonResponse({"error": "Node not found"}, status=404)


# =====================================================================
# VOCAL ASSISTANT VIEWS (AVEC COORDINATEUR)
# =====================================================================

@csrf_exempt
def vocal_assistant(request):
    """
    Vocal assistant chatbot with full agent orchestration via coordinator.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    text_prompt = data.get("textPrompt")
    if not text_prompt or text_prompt.strip() == "":
        return JsonResponse({"error": "Veuillez fournir un texte ou message de parole."}, status=400)
    
    client = get_ai_client()
    
    try:
        # Récupérer tous les nœuds pour le contexte
        all_nodes = [n.to_dict() for n in KnowledgeNode.objects.all()]
        
        # Définir les agents disponibles
        agents = {
            "collector": run_collector_agent,
            "structurer": run_structurer_agent,
            "analyst": run_analyst_agent,
            "exploitation": run_exploitation_agent,
            "vocal": run_vocal_agent
        }
        
        # Métadonnées
        metadata = {
            "language": data.get("language", "Français"),
            "persona": data.get("persona", "citizen"),
            "country": data.get("country"),
            "theme": data.get("theme"),
            "channel": data.get("channel", "vocal"),
            "intent": data.get("intent"),
            "all_nodes": all_nodes
        }
        
        # Récupérer l'ID de conversation
        conversation_id = data.get("conversationId")
        if conversation_id:
            try:
                conversation = Conversation.objects.get(id=conversation_id)
                metadata["conversation"] = conversation
                metadata["conversation_id"] = conversation_id
            except Conversation.DoesNotExist:
                pass
        
        # Exécuter le coordinateur
        result = run_coordinator_agent(
            client=client,
            user_query=text_prompt,
            metadata=metadata,
            agents=agents
        )
        
        # Sauvegarder la conversation si utilisateur authentifié
        if request.user.is_authenticated and result.get("agentResult"):
            try:
                profile = Profile.objects.get(user=request.user)
                save_conversation(profile, text_prompt, result, data.get("channel", "vocal"))
            except Profile.DoesNotExist:
                pass
        
        return JsonResponse(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": "Erreur lors du traitement par l'assistant IA: " + str(e)}, status=500)


def save_conversation(profile, user_text, result, channel):
    """Sauvegarde la conversation en base de données."""
    try:
        agent_result = result.get("agentResult", {})
        answer_text = agent_result.get("answerText") or agent_result.get("reportText") or ""
        
        if not answer_text:
            return
        
        # Créer ou récupérer la conversation
        conversation_id = result.get("metadata", {}).get("conversation_id")
        if conversation_id:
            try:
                conversation = Conversation.objects.get(id=conversation_id, user=profile)
            except Conversation.DoesNotExist:
                conversation = Conversation.objects.create(
                    user=profile,
                    title=user_text[:50] if len(user_text) > 50 else user_text,
                    type=channel,
                    language=agent_result.get("detectedLanguage", "Français")
                )
        else:
            conversation = Conversation.objects.create(
                user=profile,
                title=user_text[:50] if len(user_text) > 50 else user_text,
                type=channel,
                language=agent_result.get("detectedLanguage", "Français")
            )
        
        # Message utilisateur
        user_message = Message.objects.create(
            conversation=conversation,
            sender="user",
            content=user_text,
            language_detected=agent_result.get("detectedLanguage"),
            is_audio=channel == "vocal"
        )
        
        # Message IA
        ai_message = Message.objects.create(
            conversation=conversation,
            sender="ai",
            content=answer_text,
            translated_content=agent_result.get("translatedText"),
            language_detected=agent_result.get("detectedLanguage")
        )
        
        # Mettre à jour le compteur
        conversation.message_count = conversation.messages.count()
        conversation.detected_language = agent_result.get("detectedLanguage")
        conversation.save()
        
    except Exception as e:
        print(f"[Save] Erreur sauvegarde conversation: {e}")


# =====================================================================
# CONVERSATION VIEWS
# =====================================================================

def list_conversations(request):
    """List all conversations for the current user"""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        conversations = Conversation.objects.filter(user=profile, is_active=True)
        return JsonResponse({
            "conversations": [c.to_dict() for c in conversations]
        })
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)


def get_conversation(request, conversation_id):
    """Get a specific conversation with all messages"""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        conversation = Conversation.objects.get(id=conversation_id, user=profile)
        return JsonResponse({"conversation": conversation.to_dict()})
    except (Profile.DoesNotExist, Conversation.DoesNotExist):
        return JsonResponse({"error": "Conversation not found"}, status=404)


@csrf_exempt
def delete_conversation(request, conversation_id):
    """Delete (soft) a conversation"""
    if request.method != "DELETE":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        conversation = Conversation.objects.get(id=conversation_id, user=profile)
        conversation.is_active = False
        conversation.save()
        return JsonResponse({"success": True})
    except (Profile.DoesNotExist, Conversation.DoesNotExist):
        return JsonResponse({"error": "Conversation not found"}, status=404)


# =====================================================================
# DOCUMENT VIEWS
# =====================================================================

def list_documents(request):
    """List all documents"""
    documents = Document.objects.all()
    
    # Filter by user
    user_id = request.GET.get("userId")
    if user_id and request.user.is_authenticated:
        try:
            profile = Profile.objects.get(user_id=user_id)
            documents = documents.filter(uploaded_by=profile)
        except Profile.DoesNotExist:
            pass
    
    # Filter by knowledge node
    node_id = request.GET.get("nodeId")
    if node_id:
        try:
            node = KnowledgeNode.objects.get(node_id=node_id)
            documents = documents.filter(knowledge_node=node)
        except KnowledgeNode.DoesNotExist:
            pass
    
    # Filter by type
    doc_type = request.GET.get("type")
    if doc_type:
        documents = documents.filter(document_type=doc_type)
    
    # Filter by status
    status = request.GET.get("status")
    if status:
        documents = documents.filter(status=status)
    
    return JsonResponse({
        "documents": [d.to_dict() for d in documents]
    })


def get_document(request, document_id):
    """Get a specific document"""
    try:
        document = Document.objects.get(document_id=document_id)
        document.views_count += 1
        document.save()
        return JsonResponse({"document": document.to_dict()})
    except Document.DoesNotExist:
        return JsonResponse({"error": "Document not found"}, status=404)


@csrf_exempt
def upload_document(request):
    """Upload a new document"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
    # Get form data
    title = request.POST.get("title")
    description = request.POST.get("description")
    document_type = request.POST.get("documentType")
    category = request.POST.get("category", "reference")
    language = request.POST.get("language")
    country = request.POST.get("country")
    region = request.POST.get("region")
    ethnolinguistic_group = request.POST.get("ethnolinguisticGroup")
    author = request.POST.get("author")
    organization = request.POST.get("organization")
    tags = request.POST.get("tags", "[]")
    knowledge_node_id = request.POST.get("knowledgeNodeId")
    conversation_id = request.POST.get("conversationId")
    
    if not title:
        return JsonResponse({"error": "Title is required"}, status=400)
    
    if "file" not in request.FILES:
        return JsonResponse({"error": "File is required"}, status=400)
    
    file = request.FILES["file"]
    
    # Generate document ID
    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    
    # Compute file size
    file_size = file.size
    
    # Compute checksum
    file_content = file.read()
    checksum = hashlib.md5(file_content).hexdigest()
    file.seek(0)
    
    # Get file extension
    file_extension = file.name.split(".")[-1].lower() if "." in file.name else ""
    
    # Parse tags
    try:
        tags_list = json.loads(tags) if isinstance(tags, str) else tags
    except:
        tags_list = []
    
    # Get knowledge node
    knowledge_node = None
    if knowledge_node_id:
        try:
            knowledge_node = KnowledgeNode.objects.get(node_id=knowledge_node_id)
        except KnowledgeNode.DoesNotExist:
            pass
    
    # Get conversation
    conversation = None
    if conversation_id:
        try:
            conversation = Conversation.objects.get(id=conversation_id)
        except Conversation.DoesNotExist:
            pass
    
    # Create document
    document = Document.objects.create(
        document_id=doc_id,
        title=title,
        description=description,
        document_type=document_type or "other",
        category=category,
        file=file,
        file_name=file.name,
        file_size=file_size,
        file_extension=file_extension,
        checksum=checksum,
        language=language,
        country=country,
        region=region,
        ethnolinguistic_group=ethnolinguistic_group,
        author=author,
        organization=organization,
        tags=tags_list,
        knowledge_node=knowledge_node,
        conversation=conversation,
        uploaded_by=profile,
        status="pending",
        is_public=False,
        consent_obtained=True,
        consent_date=timezone.now()
    )
    
    return JsonResponse({
        "success": True,
        "document": document.to_dict()
    }, status=201)


@csrf_exempt
def delete_document(request, document_id):
    """Delete a document"""
    if request.method != "DELETE":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        document = Document.objects.get(document_id=document_id)
        
        # Check permission
        if document.uploaded_by != profile and profile.role != "moderator":
            return JsonResponse({"error": "Permission denied"}, status=403)
        
        document.delete()
        return JsonResponse({"success": True})
    except (Profile.DoesNotExist, Document.DoesNotExist):
        return JsonResponse({"error": "Document not found"}, status=404)


@csrf_exempt
def document_version(request, document_id):
    """Add a new version to a document"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        document = Document.objects.get(document_id=document_id)
        
        if "file" not in request.FILES:
            return JsonResponse({"error": "File is required"}, status=400)
        
        file = request.FILES["file"]
        version_notes = request.POST.get("versionNotes", "")
        
        # Count existing versions
        version_count = document.versions.count()
        
        # Create new version
        version = DocumentVersion.objects.create(
            document=document,
            version_number=version_count + 1,
            version_notes=version_notes,
            file=file,
            file_size=file.size,
            checksum=hashlib.md5(file.read()).hexdigest(),
            created_by=profile
        )
        
        return JsonResponse({
            "success": True,
            "version": version.to_dict()
        })
    except (Profile.DoesNotExist, Document.DoesNotExist):
        return JsonResponse({"error": "Document not found"}, status=404)


@csrf_exempt
def document_annotation(request, document_id):
    """Add an annotation to a document"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    try:
        profile = Profile.objects.get(user=request.user)
        document = Document.objects.get(document_id=document_id)
    except (Profile.DoesNotExist, Document.DoesNotExist):
        return JsonResponse({"error": "Document not found"}, status=404)
    
    annotation = DocumentAnnotation.objects.create(
        document=document,
        created_by=profile,
        annotation_type=data.get("type", "comment"),
        content=data.get("content", ""),
        page_number=data.get("pageNumber"),
        start_offset=data.get("startOffset"),
        end_offset=data.get("endOffset"),
        bounding_box=data.get("boundingBox", {}),
        metadata=data.get("metadata", {})
    )
    
    return JsonResponse({
        "success": True,
        "annotation": annotation.to_dict()
    }, status=201)


@csrf_exempt
def process_document(request, document_id):
    """Process a document with AI (OCR, translation, etc.)"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    try:
        document = Document.objects.get(document_id=document_id)
    except Document.DoesNotExist:
        return JsonResponse({"error": "Document not found"}, status=404)
    
    processing_type = data.get("processingType")
    if not processing_type:
        return JsonResponse({"error": "Processing type required"}, status=400)
    
    # Create processing task
    processing = DocumentProcessing.objects.create(
        document=document,
        processing_type=processing_type,
        status="pending"
    )
    
    return JsonResponse({
        "success": True,
        "processing": processing.to_dict()
    }, status=202)


# =====================================================================
# MEDIA VIEWS
# =====================================================================

def list_media(request):
    """List media resources"""
    media = MediaResource.objects.all()
    
    media_type = request.GET.get("type")
    if media_type:
        media = media.filter(media_type=media_type)
    
    node_id = request.GET.get("nodeId")
    if node_id:
        try:
            node = KnowledgeNode.objects.get(node_id=node_id)
            media = media.filter(knowledge_node=node)
        except KnowledgeNode.DoesNotExist:
            pass
    
    return JsonResponse({
        "media": [m.to_dict() for m in media]
    })


@csrf_exempt
def upload_media(request):
    """Upload a media resource"""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)
    
    title = request.POST.get("title")
    media_type = request.POST.get("mediaType")
    url = request.POST.get("url")
    description = request.POST.get("description")
    knowledge_node_id = request.POST.get("knowledgeNodeId")
    
    if not title or not media_type or not url:
        return JsonResponse({"error": "Title, mediaType and url are required"}, status=400)
    
    knowledge_node = None
    if knowledge_node_id:
        try:
            knowledge_node = KnowledgeNode.objects.get(node_id=knowledge_node_id)
        except KnowledgeNode.DoesNotExist:
            pass
    
    media = MediaResource.objects.create(
        title=title,
        media_type=media_type,
        url=url,
        description=description,
        knowledge_node=knowledge_node,
        uploaded_by=profile
    )
    
    return JsonResponse({
        "success": True,
        "media": media.to_dict()
    }, status=201)


# =====================================================================
# NOTIFICATION VIEWS
# =====================================================================

def list_notifications(request):
    """List notifications for current user"""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        notifications = Notification.objects.filter(user=profile)
        
        # Filter unread
        unread_only = request.GET.get("unreadOnly", "false").lower() == "true"
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        return JsonResponse({
            "notifications": [n.to_dict() for n in notifications]
        })
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)


@csrf_exempt
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    if request.method not in ["PUT", "PATCH"]:
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        notification = Notification.objects.get(id=notification_id, user=profile)
        notification.is_read = True
        notification.save()
        return JsonResponse({"success": True})
    except (Profile.DoesNotExist, Notification.DoesNotExist):
        return JsonResponse({"error": "Notification not found"}, status=404)


@csrf_exempt
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    if request.method not in ["PUT", "PATCH"]:
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Not authenticated"}, status=401)
    
    try:
        profile = Profile.objects.get(user=request.user)
        Notification.objects.filter(user=profile, is_read=False).update(is_read=True)
        return JsonResponse({"success": True})
    except Profile.DoesNotExist:
        return JsonResponse({"error": "Profile not found"}, status=404)


# =====================================================================
# RECOMMENDATION VIEWS
# =====================================================================

def recommend(request):
    """Returns a filtered list of recommendations."""
    theme = request.GET.get("theme")
    
    items = [
        {
            "id": "rec-1",
            "title": "Planification Agricole Précoce (Zaï)",
            "theme": "agriculture",
            "origin": "Burkina Faso / Sahel",
            "content": "La saison sèche approche. Commencez dès maintenant à délimiter les poquets de Zaï d'un diamètre de 30cm sur les sols arides (Zippellé) pour laisser murir le compost organique avant les semailles.",
            "actionLabel": "Découvrir la fiche technique du Zaï",
        },
        {
            "id": "rec-2",
            "title": "Préservation Ethnobotanique de l'Artemisia",
            "theme": "health",
            "origin": "Afrique du Sud",
            "content": "Pour préserver les populations sauvages d'Artemisia Afra (Umhlonyane), privilégiez la récolte par taille douce des sommités fleuries sans arracher la racine de la plante.",
            "actionLabel": "Consulter la charte Nagoya locale",
        },
        {
            "id": "rec-3",
            "title": "Intégration d'écriture classique en classe",
            "theme": "education",
            "origin": "Éthiopie / Corne de l'Afrique",
            "content": "Associez les caractères de base du Gé'ez aux devoirs d'expression graphique pour stimuler la perception géométrique et la fierté historique des plus jeunes apprenants.",
            "actionLabel": "Télécharger l'abugida Gé'ez d'initiation",
        },
        {
            "id": "rec-4",
            "title": "Gouvernance et résolutions de conflits durables",
            "theme": "governance",
            "origin": "Mali",
            "content": "Inspirez-vous de l'Article 24 de la Charte de Kurukan Fuga pour instaurer des comités de médiation paritaires basés sur l'écoute active s'appuyant sur l'humour traditionnel de cousinage (Sanankouya).",
            "actionLabel": "Lire les 44 Articles de Kurukan Fuga",
        }
    ]
    
    if theme and theme != "all":
        items = [i for i in items if i["theme"] == theme]
    
    return JsonResponse(items, safe=False)


# =====================================================================
# ACTIVITY LOG VIEWS
# =====================================================================

def list_activities(request):
    """List activity logs"""
    limit = int(request.GET.get("limit", 50))
    activities = ActivityLog.objects.all()[:limit]
    
    return JsonResponse({
        "activities": [a.to_dict() for a in activities]
    })


# =====================================================================
# REPORT VIEWS
# =====================================================================

@csrf_exempt
def generate_report(request):
    """Generates custom Markdown strategic study using all agents."""
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)
    
    topic = data.get("topic")
    if not topic:
        return JsonResponse({"error": "Le sujet du rapport d'analyse est obligatoire"}, status=400)
    
    client = get_ai_client()
    
    try:
        all_nodes = [n.to_dict() for n in KnowledgeNode.objects.all()]
        
        # Définir les agents
        agents = {
            "collector": run_collector_agent,
            "structurer": run_structurer_agent,
            "analyst": run_analyst_agent,
            "exploitation": run_exploitation_agent
        }
        
        # Métadonnées
        metadata = {
            "language": data.get("language", "Français"),
            "persona": data.get("persona", "researcher"),
            "country": data.get("country"),
            "theme": data.get("theme"),
            "intent": "report",
            "report_mode": True,
            "all_nodes": all_nodes,
            "nodeIds": data.get("nodeIds", [])
        }
        
        # Exécuter le coordinateur
        result = run_coordinator_agent(
            client=client,
            user_query=topic,
            metadata=metadata,
            agents=agents
        )
        
        return JsonResponse(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": "Erreur lors de la génération du rapport: " + str(e)}, status=500)


# =====================================================================
# STATIC FILE / DEV PROXY SERVICES
# =====================================================================

def python_source(request):
    """Retrieve raw python agent code from exploitation_agent.py."""
    try:
        file_path = os.path.join(settings.BASE_DIR, "sanka_app", "agents", "exploitation_agent.py")
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()
        return JsonResponse({"code": code})
    except Exception:
        return JsonResponse({"code": "# Python Agent missing or custom written"})


def dev_proxy(request, path=""):
    """Reverse proxies frontend requests to Vite dev server on port 5173."""
    vite_url = f"http://localhost:5173/{path}"
    if request.GET:
        vite_url += f"?{request.GET.urlencode()}"
    
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ('host', 'content-length')}
    
    try:
        response = requests.request(
            method=request.method,
            url=vite_url,
            headers=headers,
            data=request.body,
            stream=True,
            timeout=10
        )
        
        django_response = StreamingHttpResponse(
            response.iter_content(chunk_size=4096),
            status=response.status_code
        )
        
        hop_by_hop_headers = {
            'connection',
            'keep-alive',
            'proxy-authenticate',
            'proxy-authorization',
            'te',
            'trailers',
            'transfer-encoding',
            'upgrade',
        }
        for k, v in response.headers.items():
            if k.lower() not in hop_by_hop_headers:
                django_response[k] = v
        
        return django_response
    except requests.exceptions.RequestException as e:
        return HttpResponse(
            f"Vite development server is not running or unreachable at {vite_url}. Please ensure you run 'npm run dev' to start Vite on port 5173. Details: {e}",
            status=502
        )


def spa_fallback(request, path=""):
    """Serves compiled static assets or defaults to index.html for React routing."""
    dist_dir = os.path.join(settings.BASE_DIR, 'dist')
    
    if path:
        file_path = os.path.join(dist_dir, path)
        if os.path.commonpath([dist_dir, os.path.abspath(file_path)]) == dist_dir:
            if os.path.isfile(file_path):
                return FileResponse(open(file_path, 'rb'))
    
    index_path = os.path.join(dist_dir, 'index.html')
    if os.path.exists(index_path):
        return FileResponse(open(index_path, 'rb'))
    
    raise Http404("Index file not found in build directory. Please build the frontend first via 'npm run build'.")