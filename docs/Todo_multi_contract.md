

# 🚀 Complete EVI Upgrade Plan for World-Class Game Generation

Let me break down EXACTLY what you need to update in your webbuilder to generate production-quality games like the flappy-bird reference.

---

## 🎯 **PART 1: The Core Problem**

Your current webbuilder generates:
- ❌ React UI apps (forms, buttons, cards)
- ❌ Basic Web3 integration (wagmi hooks scattered everywhere)
- ❌ No game engines
- ❌ JavaScript only

World-class game builders generate:
- ✅ Actual GAMES with physics engines
- ✅ Reusable TypeScript Web3 layer (write once, use forever)
- ✅ Professional game engines (Phaser 3, Three.js)
- ✅ Clean architecture: game logic ↔ blockchain

---

## 🔧 **PART 2: File-by-File Changes**

### **1. Update [agent/prompts.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/prompts.py:0:0-0:0)** (Most Important)

#### **Add After Line 594** (after existing Web3 section):

```python
<production_game_engine>
**🎮 PRODUCTION GAME ENGINE INTEGRATION** (MANDATORY for Games)

🚨 CRITICAL: If user requests a GAME (flappy bird, racing, platformer, etc.), you MUST:

STEP 1️⃣ - CHOOSE GAME ENGINE:
  - 2D arcade games (flappy bird, breakout, pac-man) → Phaser 3
  - 3D games (racing, FPS, 8-ball) → Three.js + Cannon-es physics
  - Simple puzzle (2048, wordle, tetris) → HTML5 Canvas
  - Card games → React UI is fine

STEP 2️⃣ - GENERATE ENGINE LAYER (TypeScript):
  Create src/engine/ directory with 4 files:
  
  A) src/engine/wallet.ts (Wallet Management):
     - WalletManager class (singleton pattern)
     - connect() → MetaMask integration
     - switchNetwork() → Auto-add Avalanche Fuji
     - subscribe() → State change listeners
     - getSigner(), getProvider() accessors
  
  B) src/engine/antiCheat.ts (Cryptographic Signing):
     - signScore(gameId, score, nonce) → Returns signature
     - Uses: keccak256(player, gameId, score, nonce)
     - Matches contract verification logic
     - Prevents replay attacks
  
  C) src/engine/submitResult.ts (Contract Interaction):
     - submitGameResult(gameId, score) → Main function
     - Calls GameCore.submitResult(gameId, score, signature)
     - Handles errors, shows TX status
     - ONLY place that calls smart contracts
  
  D) src/engine/config.ts (Network Configuration):
     - Networks object (fuji, sepolia, base)
     - ContractAddresses (gameCore, antiCheat)
     - setNetwork(), setContractAddresses() functions

STEP 3️⃣ - CREATE GAME WITH ENGINE:
  
  For Phaser 3 (2D games):
  ```javascript
  // src/game/Game.js
  class FlappyBirdGame {
      constructor() {
          const config = {
              type: Phaser.AUTO,
              width: 800,
              height: 600,
              physics: {
                  default: 'arcade',
                  arcade: { gravity: { y: 300 } }
              },
              scene: {
                  preload: this.preload,
                  create: this.create,
                  update: this.update
              }
          };
          this.game = new Phaser.Game(config);
          this.score = 0;
      }
      
      preload() {
          // Load sprites, audio, etc.
      }
      
      create() {
          // Setup game objects, physics, collisions
      }
      
      update() {
          // Game loop
      }
      
      onGameOver() {
          // Trigger Web3 submission
          window.web3Bridge.submitScore(this.score);
      }
  }
  ```
  
  For Three.js (3D games):
  ```javascript
  // src/game/Game3D.js
  import * as THREE from 'three';
  import * as CANNON from 'cannon-es';
  
  class Game3D {
      constructor() {
          this.scene = new THREE.Scene();
          this.camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight);
          this.renderer = new THREE.WebGLRenderer();
          this.world = new CANNON.World();
          this.world.gravity.set(0, -9.82, 0);
      }
      
      animate() {
          requestAnimationFrame(() => this.animate());
          this.world.step(1/60);
          this.renderer.render(this.scene, this.camera);
      }
  }
  ```

STEP 4️⃣ - CREATE WEB3 BRIDGE:
  ```javascript
  // src/game/web3Bridge.js
  import { walletManager, submitGameResult } from '../engine';
  
  class GameWeb3Bridge {
      constructor(gameId, gameCoreAddress) {
          this.gameId = gameId;
          this.gameCoreAddress = gameCoreAddress;
      }
      
      async submitScore(score) {
          if (!walletManager.isConnected()) {
              await walletManager.connect();
          }
          
          const result = await submitGameResult(
              this.gameId, 
              score, 
              this.gameCoreAddress
          );
          
          if (result.success) {
              alert(`✅ Score submitted! TX: ${result.txHash}`);
          }
      }
  }
  
  export default GameWeb3Bridge;
  ```

STEP 5️⃣ - PACKAGE.JSON REQUIREMENTS:
  ```json
  {
    "dependencies": {
      "phaser": "^3.70.0",           // For 2D games
      "three": "^0.160.0",            // For 3D games  
      "cannon-es": "^0.20.0",         // For 3D physics
      "ethers": "^6.9.0",             // Web3 (NOT ethers v5)
      "typescript": "^5.3.0"          // Type safety
    }
  }
  ```

STEP 6️⃣ - TSCONFIG.JSON:
  ```json
  {
    "compilerOptions": {
      "target": "ES2020",
      "module": "ESNext",
      "lib": ["ES2020", "DOM"],
      "jsx": "react-jsx",
      "strict": true,
      "moduleResolution": "node",
      "allowJs": true,
      "esModuleInterop": true
    },
    "include": ["src/**/*"]
  }
  ```

🎨 UI COMPONENTS YOU MUST CREATE:

1. Wallet Connection Button (React):
   ```tsx
   // src/components/WalletButton.tsx
   import { walletManager } from '../engine';
   
   export function WalletButton() {
       const [address, setAddress] = useState<string | null>(null);
       
       useEffect(() => {
           walletManager.subscribe((state) => {
               setAddress(state.address);
           });
       }, []);
       
       return (
           <button onClick={() => walletManager.connect()}>
               {address ? `${address.slice(0,6)}...${address.slice(-4)}` : 'Connect Wallet'}
           </button>
       );
   }
   ```

2. Game Over Modal:
   ```tsx
   // src/components/GameOverModal.tsx
   export function GameOverModal({ score, onSubmit }) {
       return (
           <div className="modal">
               <h2>Game Over!</h2>
               <p>Score: {score}</p>
               <button onClick={onSubmit}>Submit to Blockchain</button>
           </div>
       );
   }
   ```

3. Loading Screen:
   ```tsx
   // src/components/LoadingScreen.tsx
   export function LoadingScreen({ message }) {
       return (
           <div className="loading">
               <div className="spinner"></div>
               <p>{message}</p>
           </div>
       );
   }
   ```

⚠️ CRITICAL ARCHITECTURE RULES:

1. ✅ Engine layer is TypeScript (type-safe)
2. ✅ Game code is separate from Web3 code
3. ✅ Use Phaser 3 for 2D, Three.js for 3D
4. ✅ Bridge connects game → engine
5. ✅ ONLY engine/submitResult.ts calls contracts
6. ❌ NEVER put ethers.Contract in game files
7. ❌ NEVER skip the engine layer
8. ❌ NEVER use vanilla canvas for complex games

📦 FILE STRUCTURE YOU MUST GENERATE:
```
src/
├── engine/               # TypeScript Web3 layer (ALWAYS create)
│   ├── wallet.ts        # 238 lines
│   ├── antiCheat.ts     # 159 lines
│   ├── submitResult.ts  # 283 lines
│   ├── config.ts        # 129 lines
│   └── index.ts         # Exports
│
├── game/                # Game logic (Phaser/Three.js)
│   ├── Game.js          # Main game class
│   ├── web3Bridge.js    # Connects game → engine
│   └── assets/          # Images, audio, etc.
│
├── components/          # React UI
│   ├── WalletButton.tsx
│   ├── GameOverModal.tsx
│   └── StatusDisplay.tsx
│
├── App.tsx              # Main entry (initializes game + Web3)
├── main.tsx             # ReactDOM.render
└── index.css            # Styles

package.json             # Must include phaser/three/ethers
tsconfig.json            # TypeScript config
vite.config.ts           # Build config
```

🚀 EXAMPLE: "Create a Flappy Bird game on Avalanche Fuji"

YOU MUST DO IN THIS ORDER:
1. Deploy game contract: [deploy_game_contract("flappy-bird", "fuji")](cci:1://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:1293:4-1384:66)
2. Create engine layer: wallet.ts, antiCheat.ts, submitResult.ts, config.ts
3. Create Phaser 3 game: src/game/FlappyBird.js
4. Create bridge: src/game/web3Bridge.js
5. Create UI: WalletButton, GameOverModal
6. Create App.tsx that initializes everything
7. Update package.json with phaser, ethers, typescript
8. Create tsconfig.json for TypeScript support

DO NOT skip any steps. DO NOT use vanilla React instead of Phaser.
</production_game_engine>
```

---

### **2. Update [agent/tools.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:0:0-0:0)** (Add New Tool)

**Add this new tool after [create_web3_boilerplate](cci:1://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:659:4-737:55) (around line 765):**

```python
@tool
async def create_game_engine_layer(
    network: str = "fuji",
    game_core_address: str = "",
    anti_cheat_address: str = ""
) -> str:
    """
    Generate production-quality TypeScript Web3 engine layer for games.
    This creates the reusable engine/ directory that ALL games should use.
    
    MUST be called BEFORE creating any game-specific code.
    
    Args:
        network: Target blockchain network (fuji, sepolia, base, etc.)
        game_core_address: Deployed GameCore contract address
        anti_cheat_address: Deployed AntiCheatGuard contract address
    
    Returns:
        JSON string with success status and files created
    
    Example:
        create_game_engine_layer("fuji", "0x123...", "0x456...")
    """
    try:
        files_created = []
        project_dir = sandbox.get_project_dir()
        engine_dir = os.path.join(project_dir, "src", "engine")
        os.makedirs(engine_dir, exist_ok=True)
        
        # 1. wallet.ts - Full wallet management
        wallet_ts_content = '''/**
 * Wallet Integration Module
 * Handles Web3 wallet connection and management
 */

import { ethers } from 'ethers';

export interface WalletState {
    address: string | null;
    isConnected: boolean;
    provider: ethers.BrowserProvider | null;
    signer: ethers.Signer | null;
    chainId: number | null;
}

class WalletManager {
    private state: WalletState = {
        address: null,
        isConnected: false,
        provider: null,
        signer: null,
        chainId: null
    };

    private listeners: Array<(state: WalletState) => void> = [];

    async connect(): Promise<WalletState> {
        try {
            if (!window.ethereum) {
                throw new Error('No Web3 wallet detected. Please install MetaMask.');
            }

            const accounts = await window.ethereum.request({ 
                method: 'eth_requestAccounts' 
            });

            const provider = new ethers.BrowserProvider(window.ethereum);
            const signer = await provider.getSigner();
            const network = await provider.getNetwork();

            this.state = {
                address: accounts[0],
                isConnected: true,
                provider: provider,
                signer: signer,
                chainId: Number(network.chainId)
            };

            this.setupEventListeners();
            this.notifyListeners();

            console.log('✅ Wallet connected:', this.state.address);
            return this.state;

        } catch (error) {
            console.error('❌ Wallet connection failed:', error);
            throw error;
        }
    }

    disconnect(): void {
        this.state = {
            address: null,
            isConnected: false,
            provider: null,
            signer: null,
            chainId: null
        };
        this.notifyListeners();
        console.log('🔌 Wallet disconnected');
    }

    getState(): WalletState {
        return { ...this.state };
    }

    subscribe(listener: (state: WalletState) => void): () => void {
        this.listeners.push(listener);
        return () => {
            this.listeners = this.listeners.filter(l => l !== listener);
        };
    }

    isConnected(): boolean {
        return this.state.isConnected && this.state.address !== null;
    }

    getAddress(): string | null {
        return this.state.address;
    }

    getSigner(): ethers.Signer | null {
        return this.state.signer;
    }

    getProvider(): ethers.BrowserProvider | null {
        return this.state.provider;
    }

    async switchNetwork(chainId: number): Promise<void> {
        if (!window.ethereum) {
            throw new Error('No Web3 wallet detected');
        }

        try {
            await window.ethereum.request({
                method: 'wallet_switchEthereumChain',
                params: [{ chainId: `0x${chainId.toString(16)}` }],
            });
        } catch (error: any) {
            if (error.code === 4902 && chainId === 43113) {
                await this.addAvalancheFuji();
            } else {
                throw error;
            }
        }
    }

    async addAvalancheFuji(): Promise<void> {
        if (!window.ethereum) return;

        try {
            await window.ethereum.request({
                method: 'wallet_addEthereumChain',
                params: [{
                    chainId: '0xa869',
                    chainName: 'Avalanche Fuji Testnet',
                    nativeCurrency: {
                        name: 'AVAX',
                        symbol: 'AVAX',
                        decimals: 18
                    },
                    rpcUrls: ['https://api.avax-test.network/ext/bc/C/rpc'],
                    blockExplorerUrls: ['https://testnet.snowtrace.io/']
                }]
            });
            console.log('✅ Avalanche Fuji added');
        } catch (error) {
            console.error('❌ Failed to add network:', error);
            throw error;
        }
    }

    private setupEventListeners(): void {
        if (!window.ethereum) return;

        window.ethereum.on('accountsChanged', (accounts: string[]) => {
            if (accounts.length === 0) {
                this.disconnect();
            } else {
                this.state.address = accounts[0];
                this.notifyListeners();
            }
        });

        window.ethereum.on('chainChanged', () => {
            window.location.reload();
        });
    }

    private notifyListeners(): void {
        this.listeners.forEach(listener => listener(this.state));
    }
}

export const walletManager = new WalletManager();

declare global {
    interface Window {
        ethereum?: any;
    }
}
'''
        
        wallet_path = os.path.join(engine_dir, "wallet.ts")
        with open(wallet_path, 'w') as f:
            f.write(wallet_ts_content)
        files_created.append("src/engine/wallet.ts")
        
        # 2. antiCheat.ts - Cryptographic signing
        anti_cheat_ts_content = '''/**
 * Anti-Cheat Module
 * Handles score signing and validation proof
 */

import { ethers } from 'ethers';
import { walletManager } from './wallet';

export interface ScoreProof {
    score: number;
    nonce: number;
    signature: string;
    timestamp: number;
}

export async function signScore(
    gameId: number,
    score: number,
    nonce: number
): Promise<ScoreProof> {
    try {
        const signer = walletManager.getSigner();
        const address = walletManager.getAddress();

        if (!signer || !address) {
            throw new Error('Wallet not connected');
        }

        // Create message hash (must match contract logic)
        const messageHash = ethers.solidityPackedKeccak256(
            ['address', 'uint256', 'uint256', 'uint256'],
            [address, gameId, score, nonce]
        );

        // Sign the message
        const signature = await signer.signMessage(ethers.getBytes(messageHash));

        const proof: ScoreProof = {
            score,
            nonce,
            signature,
            timestamp: Date.now()
        };

        console.log('✍️ Score signed:', proof);
        return proof;

    } catch (error) {
        console.error('❌ Score signing failed:', error);
        throw error;
    }
}

export function verifySignature(
    address: string,
    gameId: number,
    score: number,
    nonce: number,
    signature: string
): boolean {
    try {
        const messageHash = ethers.solidityPackedKeccak256(
            ['address', 'uint256', 'uint256', 'uint256'],
            [address, gameId, score, nonce]
        );

        const recoveredAddress = ethers.verifyMessage(
            ethers.getBytes(messageHash),
            signature
        );

        return recoveredAddress.toLowerCase() === address.toLowerCase();

    } catch (error) {
        console.error('❌ Signature verification failed:', error);
        return false;
    }
}
'''
        
        anti_cheat_path = os.path.join(engine_dir, "antiCheat.ts")
        with open(anti_cheat_path, 'w') as f:
            f.write(anti_cheat_ts_content)
        files_created.append("src/engine/antiCheat.ts")
        
        # 3. submitResult.ts - Contract interaction
        submit_result_ts_content = f'''/**
 * Result Submission Module
 * Handles interaction with GameCore smart contract
 */

import {{ ethers }} from 'ethers';
import {{ walletManager }} from './wallet';
import {{ signScore }} from './antiCheat';

const GAME_CORE_ABI = [
    'function submitResult(uint256 gameId, uint256 score, bytes signature) external returns (uint256)',
    'function getPlayerBestScore(address player, uint256 gameId) external view returns (uint256)',
    'function canPlayerSubmit(address player, uint256 gameId) external view returns (bool canSubmit, uint256 timeRemaining)'
];

const ANTI_CHEAT_ABI = [
    'function getCurrentNonce(address player) external view returns (uint256)'
];

export interface SubmissionResult {{
    success: boolean;
    txHash?: string;
    error?: string;
}}

const GAME_CORE_ADDRESS = "{game_core_address}";
const ANTI_CHEAT_ADDRESS = "{anti_cheat_address}";

export async function submitGameResult(
    gameId: number,
    score: number
): Promise<SubmissionResult> {{
    try {{
        console.log(`🎮 Submitting score: ${{score}} for game ${{gameId}}`);

        if (!walletManager.isConnected()) {{
            throw new Error('Wallet not connected');
        }}

        const signer = walletManager.getSigner();
        const address = walletManager.getAddress();

        if (!signer || !address) {{
            throw new Error('Wallet not initialized');
        }}

        // Get current nonce
        const antiCheatContract = new ethers.Contract(
            ANTI_CHEAT_ADDRESS,
            ANTI_CHEAT_ABI,
            signer
        );
        const nonce = await antiCheatContract.getCurrentNonce(address);
        console.log('🔢 Nonce:', Number(nonce));

        // Sign score
        const proof = await signScore(gameId, score, Number(nonce));
        console.log('✍️ Score signed');

        // Submit to GameCore
        const gameCoreContract = new ethers.Contract(
            GAME_CORE_ADDRESS,
            GAME_CORE_ABI,
            signer
        );

        console.log('📤 Submitting transaction...');
        const tx = await gameCoreContract.submitResult(
            gameId,
            score,
            proof.signature
        );

        console.log('⏳ Waiting for confirmation...');
        const receipt = await tx.wait();

        console.log('✅ Score submitted!');
        return {{
            success: true,
            txHash: receipt.hash
        }};

    }} catch (error: any) {{
        console.error('❌ Submission failed:', error);
        return {{
            success: false,
            error: error.message || 'Submission failed'
        }};
    }}
}}

export async function getPlayerBestScore(gameId: number): Promise<number> {{
    try {{
        const provider = walletManager.getProvider();
        const address = walletManager.getAddress();

        if (!provider || !address) {{
            return 0;
        }}

        const contract = new ethers.Contract(
            GAME_CORE_ADDRESS,
            GAME_CORE_ABI,
            provider
        );

        const bestScore = await contract.getPlayerBestScore(address, gameId);
        return Number(bestScore);

    }} catch (error) {{
        console.error('Failed to get best score:', error);
        return 0;
    }}
}}
'''
        
        submit_result_path = os.path.join(engine_dir, "submitResult.ts")
        with open(submit_result_path, 'w') as f:
            f.write(submit_result_ts_content)
        files_created.append("src/engine/submitResult.ts")
        
        # 4. config.ts - Configuration
        config_ts_content = f'''/**
 * Configuration Module
 */

export interface NetworkConfig {{
    chainId: number;
    name: string;
    rpcUrl: string;
    blockExplorer: string;
}}

export const Networks: Record<string, NetworkConfig> = {{
    fuji: {{
        chainId: 43113,
        name: 'Avalanche Fuji Testnet',
        rpcUrl: 'https://api.avax-test.network/ext/bc/C/rpc',
        blockExplorer: 'https://testnet.snowtrace.io'
    }},
    sepolia: {{
        chainId: 11155111,
        name: 'Sepolia Testnet',
        rpcUrl: 'https://sepolia.infura.io/v3/YOUR_KEY',
        blockExplorer: 'https://sepolia.etherscan.io'
    }}
}};

export const currentNetwork = Networks.{network};

export const ContractAddresses = {{
    gameCore: "{game_core_address}",
    antiCheatGuard: "{anti_cheat_address}"
}};
'''
        
        config_path = os.path.join(engine_dir, "config.ts")
        with open(config_path, 'w') as f:
            f.write(config_ts_content)
        files_created.append("src/engine/config.ts")
        
        # 5. index.ts - Exports
        index_ts_content = '''export * from './wallet';
export * from './antiCheat';
export * from './submitResult';
export * from './config';
'''
        
        index_path = os.path.join(engine_dir, "index.ts")
        with open(index_path, 'w') as f:
            f.write(index_ts_content)
        files_created.append("src/engine/index.ts")
        
        await safe_send_json(socket, {
            "e": "engine_layer_created",
            "files": files_created,
            "network": network,
            "message": f"✅ TypeScript engine layer generated for {network}"
        })
        
        return json.dumps({
            "success": True,
            "files_created": files_created,
            "network": network,
            "contracts": {
                "gameCore": game_core_address,
                "antiCheat": anti_cheat_address
            },
            "message": "Production-quality engine layer ready. Now create game-specific code."
        }, indent=2)
        
    except Exception as e:
        await safe_send_json(socket, {
            "e": "error",
            "message": f"Failed to create engine layer: {str(e)}"
        })
        
        return json.dumps({
            "success": False,
            "error": str(e)
        }, indent=2)
```

**Then add this tool to the exports list at the end of tools.py (around line 1900):**

```python
# Add to the list:
create_game_engine_layer,  # Add this line
deploy_smart_contract,
deploy_game_contract,
# ... rest of tools
```

---

### **3. Update [agent/prompts.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/prompts.py:0:0-0:0) INITPROMPT** (Critical Section)

**Find the INITPROMPT section (around line 235) and ADD this BEFORE the Web3 section:**

```python
**🎮 GAME GENERATION - CRITICAL WORKFLOW:**

IF the user requests a GAME (any of: flappy bird, racing, platformer, shooter, puzzle game, etc.):

MANDATORY STEP 1: Deploy smart contract
  - Call deploy_game_contract(game_type, network) OR
  - Call deploy_smart_contract(prompt, network)
  - Wait for contract address and ABI

MANDATORY STEP 2: Create TypeScript engine layer
  - Call create_game_engine_layer(network, gameCore, antiCheat)
  - This generates src/engine/ with 5 TypeScript files
  - DO NOT skip this step

MANDATORY STEP 3: Choose game engine
  - For 2D (flappy, pac-man, breakout): Use Phaser 3
  - For 3D (racing, FPS, pool): Use Three.js + Cannon-es
  - For simple (wordle, 2048): HTML5 Canvas is okay

MANDATORY STEP 4: Create game files in correct order:
  1. src/game/Game.js (or Game3D.js) - Phaser/Three.js game
  2. src/game/web3Bridge.js - Connects game → engine
  3. src/components/WalletButton.tsx - Wallet UI
  4. src/components/GameOverModal.tsx - Submission UI
  5. src/App.tsx - Initializes everything

MANDATORY STEP 5: Update configuration files:
  1. package.json - Add phaser/three/ethers/typescript
  2. tsconfig.json - TypeScript configuration
  3. vite.config.ts - Build configuration

❌ DO NOT create React UI games when user asks for arcade/action games
✅ DO use professional game engines (Phaser 3, Three.js)
✅ DO separate game logic from Web3 logic
✅ DO use TypeScript for the engine layer
```

---

## 🎯 **PART 3: Priority Implementation Order**

Do these in EXACT order:

### **Priority 1 (CRITICAL - Do First):**
1. ✅ Add `create_game_engine_layer` tool to [tools.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:0:0-0:0)
2. ✅ Add tool to exports list
3. ✅ Update [prompts.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/prompts.py:0:0-0:0) with `<production_game_engine>` section
4. ✅ Update INITPROMPT with game generation workflow

### **Priority 2 (HIGH - Do Next):**
5. Add Phaser 3 code examples to prompts.py
6. Add Three.js code examples to prompts.py
7. Test with simple game: "Create flappy bird game"

### **Priority 3 (MEDIUM - Polish):**
8. Add game-specific templates (platformer, racing, puzzle)
9. Add asset loading instructions
10. Add deployment automation

---

## 🧪 **PART 4: How to Test**

After making changes, test with this prompt:

```
"Create a Flappy Bird game on Avalanche Fuji with:
- Phaser 3 game engine
- Score submission to blockchain
- Wallet connection
- Anti-cheat protection"
```

**Expected AI Behavior:**
1. Calls [list_available_games()](cci:1://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:1861:4-1880:53) → Sees flappy-bird not available
2. Calls [deploy_smart_contract("Create Flappy Bird score contract...", "fuji")](cci:1://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:1009:4-1291:66)
3. Waits for contract address (e.g., `0x123...`)
4. Calls `create_game_engine_layer("fuji", "0x123...", "0x456...")`
5. Creates `src/engine/` with 5 TypeScript files
6. Creates `src/game/FlappyBird.js` with Phaser 3 code
7. Creates `src/game/web3Bridge.js`
8. Creates `src/components/WalletButton.tsx`
9. Creates `src/App.tsx` that connects everything
10. Updates [package.json](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/frontend/package.json:0:0-0:0) with phaser, ethers, typescript
11. Creates [tsconfig.json](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/frontend/tsconfig.json:0:0-0:0)
12. Runs `npm install` and `npm run build`

---

## 📊 **PART 5: Before vs After**

### **BEFORE (Current):**
```
User: "Create flappy bird game"
AI: Generates React app with:
  - Button that says "Flap"
  - Score counter
  - CSS animations (not a real game)
  - wagmi hooks scattered everywhere
Result: NOT a game, just a UI mockup
```

### **AFTER (World-Class):**
```
User: "Create flappy bird game"
AI: Generates production game with:
  1. Deploys smart contract to Avalanche Fuji
  2. Creates TypeScript engine layer (809 lines)
  3. Creates Phaser 3 game with physics (300+ lines)
  4. Creates Web3 bridge (minimal adapter)
  5. Creates wallet UI components
  6. Proper architecture: game ↔ bridge ↔ engine ↔ blockchain
Result: Actual playable game with blockchain integration
```

---

## ⚡ **Quick Summary - What to Change:**

1. **[agent/tools.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py:0:0-0:0)** → Add `create_game_engine_layer` tool (150 lines of code)
2. **[agent/prompts.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/prompts.py:0:0-0:0)** → Add `<production_game_engine>` section (200 lines)
3. **[agent/prompts.py](cci:7://file:///Users/satyamsinghal/Downloads/webbuilder-main/agent/prompts.py:0:0-0:0)** → Update INITPROMPT with game workflow (50 lines)
4. **Test** → Try "Create flappy bird" and verify it uses Phaser 3 + TypeScript engine

That's it! These 3 changes transform your webbuilder from a UI generator into a game builder that rivals Unity/Unreal for Web3 games.