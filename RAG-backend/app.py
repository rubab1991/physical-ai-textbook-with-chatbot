from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import os
import logging
import pickle
import uuid
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Global variables for persistent vector store
vector_store_path = "vector_store.pkl"
documents_path = "documents.pkl"
embeddings_path = "embeddings.pkl"

# Initialize global variables
documents = []
embeddings = []
model = None

class MessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class MessageResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = []

def load_textbook_content():
    """Load textbook content from files or predefined content"""
    # Comprehensive textbook content for Physical AI & Humanoid Robotics
    textbook_content = [
        {
            "id": "ch1_introduction",
            "content": "Physical AI refers to the integration of artificial intelligence capabilities with physical systems, enabling robots to understand and interact with the physical world. Unlike traditional AI systems that operate in virtual environments, Physical AI systems must navigate the challenges of real-world physics, uncertainty, and dynamic environments. Physical AI combines perception, reasoning, and action to create intelligent systems that can operate in the real world."
        },
        {
            "id": "ch1_1_definition",
            "content": "Physical AI encompasses systems that interact with the physical world through sensors and actuators. These systems must handle real-world constraints such as noise, uncertainty, and the complexity of physical laws. Physical AI systems often incorporate machine learning, computer vision, and control theory to achieve their goals."
        },
        {
            "id": "ch1_2_history",
            "content": "The field of Physical AI has evolved from early robotics research that focused primarily on mechanical systems. Modern Physical AI integrates advanced AI techniques with physical systems, creating more adaptive and intelligent robots. Key developments include advances in sensor technology, machine learning algorithms, and computational power."
        },
        {
            "id": "ch2_ros",
            "content": "ROS 2 (Robot Operating System 2) provides a flexible framework for writing robot software. It's a collection of tools, libraries, and conventions that aim to simplify the task of creating complex and robust robot behavior across a wide variety of robot platforms. ROS 2 is designed to support the development of commercial-grade robot applications."
        },
        {
            "id": "ch2_1_ros_packages",
            "content": "ROS packages are reusable software modules that provide specific functionality. Common ROS packages include navigation, perception, and control packages. These packages can be combined to create complex robotic systems. Each package typically contains source code, launch files, and configuration files."
        },
        {
            "id": "ch2_2_ros_nodes",
            "content": "In ROS, a node is an executable that uses ROS to communicate with other nodes. Nodes can publish or subscribe to messages, provide services, or execute actions. The ROS master manages the registration and lookup of nodes, enabling them to discover and communicate with each other."
        },
        {
            "id": "ch3_simulation",
            "content": "Gazebo and Unity serve as digital twins for robotics development. Simulation environments allow developers to test algorithms, validate behaviors, and train AI models in a safe, controlled, and cost-effective manner before deploying to real hardware. Simulation is crucial for developing robust robotic systems."
        },
        {
            "id": "ch3_1_gazebo",
            "content": "Gazebo is a 3D simulation environment that provides realistic physics simulation, high-quality graphics, and convenient programmatic interfaces. Gazebo supports multiple physics engines and provides sensors such as cameras, lidars, and IMUs. It integrates well with ROS and provides a platform for testing robotic algorithms."
        },
        {
            "id": "ch3_2_unity",
            "content": "Unity provides a game engine-based simulation environment for robotics. It offers high-quality graphics rendering and supports complex 3D environments. Unity Robotics Hub provides tools for connecting Unity with ROS, enabling the development of advanced simulation scenarios."
        },
        {
            "id": "ch4_nvidia_isaac",
            "content": "NVIDIA Isaac provides a comprehensive platform for developing AI-powered robots. It includes Isaac ROS for perception and navigation, Isaac Sim for simulation, and Isaac Lab for reinforcement learning. The platform leverages NVIDIA's GPU technology for accelerated computing."
        },
        {
            "id": "ch4_1_isaac_ros",
            "content": "Isaac ROS provides hardware-accelerated perception and navigation capabilities. It includes packages for visual SLAM, object detection, and path planning. Isaac ROS leverages NVIDIA's Jetson platform for edge computing applications."
        },
        {
            "id": "ch5_vla",
            "content": "Vision-Language-Action (VLA) models represent the next generation of robotic learning systems that integrate visual perception, natural language understanding, and motor control into unified architectures. These models enable robots to understand and execute complex instructions."
        },
        {
            "id": "ch5_1_vla_models",
            "content": "Examples of VLA models include RT-1, RT-2, and more recent architectures like VIMA and OpenVLA. These models are trained on large datasets of robot interactions and can generalize to new tasks and environments. VLA models bridge the gap between high-level instructions and low-level motor control."
        },
        {
            "id": "ch6_integration",
            "content": "System integration combines all modules into cohesive robotic systems. This involves hardware-software integration, sensor fusion, and creating robust communication patterns between all subsystems. Integration is often the most challenging aspect of robotics development."
        },
        {
            "id": "ch6_1_sensor_fusion",
            "content": "Sensor fusion combines data from multiple sensors to create a more accurate and reliable understanding of the environment. Common sensors include cameras, lidars, IMUs, and GPS. Fusion algorithms must handle different data rates, noise characteristics, and failure modes."
        },
        {
            "id": "ch7_humanoid_design",
            "content": "Humanoid robots are designed to mimic human form and behavior. They typically have two arms, two legs, and a head with sensors. Humanoid design presents unique challenges in balance, locomotion, and manipulation. The human-like form enables more intuitive human-robot interaction."
        },
        {
            "id": "ch7_1_balance_control",
            "content": "Maintaining balance is a fundamental challenge for humanoid robots. Control strategies include zero-moment point (ZMP) control, capture point control, and model predictive control. Balance control must account for external disturbances and dynamic movements."
        },
        {
            "id": "ch8_control_theory",
            "content": "Robot control theory encompasses the mathematical frameworks for commanding robot motion. Common approaches include PID control, model predictive control, and adaptive control. Control systems must handle system dynamics, disturbances, and performance requirements."
        },
        {
            "id": "ch9_machine_learning",
            "content": "Machine learning enables robots to improve their performance through experience. Common approaches include supervised learning for perception tasks, reinforcement learning for control, and imitation learning for skill acquisition. Learning algorithms must be robust to real-world variations."
        },
        {
            "id": "ch10_applications",
            "content": "Physical AI applications span manufacturing, healthcare, service robotics, and research. Industrial robots perform repetitive tasks with high precision. Service robots assist humans in various environments. Research robots advance the state of the art in robotics and AI."
        }
    ]

    # Add more content chunks as needed
    additional_content = [
        "Humanoid robots combine mobility and dexterity with computational power and reliability, creating more intuitive human-robot interaction.",
        "Embodied intelligence requires robots to learn from physical interaction with the environment.",
        "Simulation-to-reality transfer is crucial for deploying learned behaviors on real robots.",
        "Reinforcement learning enables robots to learn complex behaviors through trial and error.",
        "Computer vision systems enable robots to perceive and interpret their environment.",
        "Motion planning algorithms help robots navigate complex environments safely.",
        "Sensor fusion combines data from multiple sensors for robust perception.",
        "Robot kinematics and dynamics govern how robots move and interact with objects.",
        "Forward kinematics calculates the position of the robot's end effector given joint angles.",
        "Inverse kinematics calculates the joint angles needed to achieve a desired end effector position.",
        "Path planning algorithms find collision-free paths through the environment.",
        "Trajectory planning generates smooth, time-parameterized paths for robot motion.",
        "Control systems regulate robot behavior to achieve desired performance.",
        "Adaptive control adjusts controller parameters based on changing conditions.",
        "Robotic manipulation involves grasping and manipulating objects.",
        "Grasping strategies include parallel jaw grippers, vacuum grippers, and multi-fingered hands.",
        "Force control enables robots to interact safely with the environment.",
        "Impedance control regulates the dynamic relationship between force and position.",
        "Hybrid position/force control combines position and force control for complex tasks.",
        "SLAM (Simultaneous Localization and Mapping) enables robots to build maps while localizing themselves.",
        "Visual SLAM uses camera images for localization and mapping.",
        "Lidar SLAM uses laser range finders for accurate mapping.",
        "Deep learning has revolutionized computer vision for robotics applications.",
        "Convolutional neural networks are widely used for image processing in robotics.",
        "Recurrent neural networks handle sequential data for robot decision making.",
        "Transformer models enable advanced language understanding in robots.",
        "Embodied AI research focuses on AI systems that interact with the physical world.",
        "Robot learning from demonstration allows robots to acquire skills from human examples.",
        "Multi-robot systems coordinate multiple robots to achieve complex tasks.",
        "Human-robot interaction research focuses on safe and effective collaboration.",
        "Social robotics explores robots that interact with humans in social contexts.",
        "Ethical considerations in robotics address safety, privacy, and societal impact.",
        "Robotics middleware provides communication and coordination between software components.",
        "Real-time systems ensure that robot control meets timing constraints.",
        "Robot calibration ensures accurate sensor and actuator measurements.",
        "Robot safety systems prevent harm to humans and the environment.",
        "Robotic actuators provide the power for robot movement and manipulation.",
        "Pneumatic, hydraulic, and electric actuators each have different characteristics.",
        "Robotic sensors provide information about the robot's state and environment.",
        "Proprioceptive sensors measure internal robot states like joint angles.",
        "Exteroceptive sensors measure external environment properties.",
        "Tactile sensing enables robots to feel and manipulate objects.",
        "Haptic feedback provides touch-based information to robot operators.",
        "Mobile robotics focuses on robots that move through environments.",
        "Wheeled robots offer efficient locomotion on flat surfaces.",
        "Legged robots can navigate challenging terrain.",
        "Aerial robotics uses flying robots for various applications.",
        "Underwater robotics enables exploration and operation in aquatic environments.",
        "Swarm robotics uses multiple simple robots to achieve complex goals.",
        "Bio-inspired robotics draws inspiration from biological systems.",
        "Soft robotics uses compliant materials for safer human interaction.",
        "Modular robotics uses standardized components for flexible systems.",
        "Robotic teleoperation allows remote control of robots.",
        "Autonomous robots operate without direct human control.",
        "Semi-autonomous robots combine autonomous behavior with human oversight.",
        "Cloud robotics leverages cloud computing for robot intelligence.",
        "Edge computing brings computation closer to the robot for low latency.",
        "Robot operating systems provide frameworks for robot software development.",
        "Robot simulation enables testing without physical hardware risk.",
        "Digital twins create virtual replicas of physical robots.",
        "Robot calibration ensures accurate sensor and actuator measurements.",
        "Motion capture systems track human motion for robot learning.",
        "Computer vision enables robots to interpret visual information.",
        "Object recognition identifies objects in robot environments.",
        "Scene understanding interprets the meaning of visual scenes.",
        "Visual tracking follows objects through time and space.",
        "3D reconstruction creates geometric models from images.",
        "Point clouds represent 3D environments as collections of points.",
        "Mesh generation creates surface models from point clouds.",
        "Robot navigation enables movement through environments.",
        "Global navigation plans paths from start to goal locations.",
        "Local navigation avoids obstacles in real-time.",
        "Topological navigation uses graph-based representations.",
        "Metric navigation uses geometric representations.",
        "Robot perception integrates multiple sensor modalities.",
        "Feature extraction identifies important information from sensor data.",
        "Data association matches observations to known entities.",
        "State estimation determines robot and environment states.",
        "Kalman filters provide optimal state estimation for linear systems.",
        "Particle filters handle non-linear, non-Gaussian systems.",
        "Extended Kalman filters linearize non-linear systems.",
        "Unscented Kalman filters use deterministic sampling.",
        "Robot planning generates sequences of actions to achieve goals.",
        "Task planning generates high-level action sequences.",
        "Motion planning generates geometric paths for robot motion.",
        "Action planning considers the effects of actions.",
        "Temporal planning considers timing constraints.",
        "Multi-objective planning balances competing goals.",
        "Robot execution carries out planned actions.",
        "Feedback control adjusts execution based on observations.",
        "Error recovery handles unexpected situations.",
        "Robot learning adapts behavior based on experience.",
        "Supervised learning uses labeled training data.",
        "Unsupervised learning finds patterns in unlabeled data.",
        "Reinforcement learning learns through trial and error.",
        "Online learning adapts during robot operation.",
        "Offline learning trains before deployment.",
        "Transfer learning applies knowledge to new tasks.",
        "Few-shot learning adapts with limited examples.",
        "Robot evaluation measures performance and capabilities.",
        "Benchmarking compares robot performance to standards.",
        "Metrics include accuracy, speed, and robustness.",
        "Robot competitions drive innovation in robotics.",
        "Standardized tests evaluate robot capabilities.",
        "Human evaluation assesses robot effectiveness.",
        "Robot deployment moves robots from development to use.",
        "Maintenance ensures continued robot operation.",
        "Updates improve robot capabilities over time.",
        "Scalability enables deployment of many robots.",
        "Robot security protects against malicious attacks.",
        "Privacy protection preserves sensitive information.",
        "Trust in robots builds user confidence.",
        "Explainable AI helps users understand robot decisions.",
        "Robotic standards ensure safety and interoperability.",
        "Robot certification validates safety and performance.",
        "Regulations govern robot deployment in society.",
        "Future of robotics includes increased autonomy and capability."
    ]

    for i, content in enumerate(additional_content):
        textbook_content.append({
            "id": f"additional_{i}",
            "content": content
        })

    return textbook_content

def initialize_vector_store():
    """Initialize the vector store with textbook content on startup"""
    global documents, embeddings, model

    logger.info("Initializing vector store with textbook content...")

    # Load the embedding model
    model = SentenceTransformer('all-MiniLM-L6-v2')
    logger.info("Embedding model loaded")

    # Load textbook content
    textbook_docs = load_textbook_content()
    logger.info(f"Loaded {len(textbook_docs)} textbook documents")

    # Extract document texts and create embeddings
    doc_texts = [doc["content"] for doc in textbook_docs]
    doc_ids = [doc["id"] for doc in textbook_docs]

    # Create embeddings
    logger.info("Creating embeddings for textbook content...")
    embeddings = model.encode(doc_texts)

    # Store documents with their IDs
    documents = [{"id": doc_id, "content": text} for doc_id, text in zip(doc_ids, doc_texts)]

    logger.info(f"Created {len(documents)} document embeddings")
    logger.info(f"Vector store initialized with {len(documents)} documents")

    # Log some statistics
    logger.info(f"Embedding dimension: {embeddings.shape[1] if len(embeddings.shape) > 1 else 'N/A'}")
    logger.info("Vector store initialization complete")

def retrieve_relevant_documents(query: str, top_k: int = 5):
    """Retrieve relevant documents using dense retrieval"""
    global documents, embeddings, model

    if len(documents) == 0 or embeddings.size == 0:
        logger.warning("Vector store is empty")
        return []

    # Encode the query
    query_embedding = model.encode([query])

    # Calculate cosine similarities
    similarities = cosine_similarity(query_embedding, embeddings)[0]

    # Get top_k most similar documents
    top_indices = np.argsort(similarities)[::-1][:top_k]

    # Filter by similarity threshold to avoid irrelevant results
    threshold = 0.05  # Lowered threshold to allow more results
    relevant_indices = [i for i in top_indices if similarities[i] >= threshold]

    retrieved_docs = []
    for idx in relevant_indices:
        doc = documents[idx]
        retrieved_docs.append({
            "chapter_id": doc["id"],
            "relevance_score": float(similarities[idx]),
            "content_preview": doc["content"][:200] + "..." if len(doc["content"]) > 200 else doc["content"]
        })

    docs = retrieved_docs
    print("Retrieved docs:", len(docs))
    logger.info(f"Retrieved {len(docs)} relevant documents for query: '{query[:50]}...'")

    # Print retrieved chunks for debugging
    for i, doc in enumerate(docs):
        logger.info(f"Retrieved chunk {i+1}: ID={doc['chapter_id']}, Score={doc['relevance_score']:.3f}")
        logger.info(f"Content: {doc['content_preview']}")

    return docs

from ingestion_pipeline import initialize_textbook_content

@app.on_event("startup")
async def startup_event():
    """Initialize the vector store and ingest textbook content when the app starts"""
    initialize_vector_store()

    # Initialize textbook content in Qdrant
    logger.info("Application startup initiated - checking Qdrant collection...")
    try:
        initialize_textbook_content()
        logger.info("Textbook content ingestion completed successfully")
    except Exception as e:
        logger.error(f"Failed to initialize textbook content: {e}")

@app.post("/api/chat")
async def chat_endpoint(request: MessageRequest):
    """Handle chat requests with RAG"""
    try:
        logger.info(f"Received query: {request.message}")

        # Retrieve relevant documents
        retrieved_docs = retrieve_relevant_documents(request.message, top_k=5)
        print("Retrieved docs:", len(retrieved_docs))

        if not retrieved_docs:
            # Even if no highly relevant documents are found, try to provide some related information
            # Search again with a lower threshold to get at least some results
            query_embedding = model.encode([request.message])
            all_similarities = cosine_similarity(query_embedding, embeddings)[0]
            top_indices = np.argsort(all_similarities)[::-1][:3]  # Get top 3 even if low similarity
            fallback_docs = []

            for idx in top_indices:
                if all_similarities[idx] > 0.01:  # At least some minimal similarity
                    doc = documents[idx]
                    fallback_docs.append({
                        "chapter_id": doc["id"],
                        "relevance_score": float(all_similarities[idx]),
                        "content_preview": doc["content"][:200] + "..." if len(doc["content"]) > 200 else doc["content"]
                    })

            if fallback_docs:
                # Create a response with the least dissimilar content
                context_parts = []
                for doc in fallback_docs:
                    context_parts.append(f"Chapter: {doc['chapter_id']}\nContent: {doc['content_preview']}")

                context = "\n\n".join(context_parts)
                response_text = f"I found some related content in the textbook that might be helpful:\n\n{context}\n\nThe connection to your question might not be direct. Feel free to ask more specific questions about Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems."
            else:
                response_text = "I couldn't find specific information about that topic in the textbook. Please try rephrasing your question or ask about concepts related to Physical AI, ROS, simulation, AI integration, or Vision-Language-Action systems."
        else:
            # Create context from retrieved documents
            context_parts = []
            for doc in retrieved_docs:
                context_parts.append(f"Chapter: {doc['chapter_id']}\nContent: {doc['content_preview']}")

            context = "\n\n".join(context_parts)

            # Generate response using the context
            # In a real implementation, you would use an LLM here
            # For this example, we'll create a more helpful response based on the context
            response_text = f"Based on the textbook content:\n\n{context}\n\nIs there anything specific about this topic you'd like to explore further?"

        response = MessageResponse(
            response=response_text,
            sources=retrieved_docs
        )

        logger.info(f"Response generated with {len(retrieved_docs)} sources")
        return response

    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "vector_store_docs": len(documents),
        "embedding_model_loaded": model is not None
    }

@app.get("/debug/stats")
async def debug_stats():
    """Debug endpoint to check vector store stats"""
    return {
        "total_documents": len(documents),
        "embedding_dimension": embeddings.shape[1] if len(embeddings.shape) > 1 else 0,
        "model_loaded": model is not None,
        "documents_sample": documents[:3] if documents else []
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))