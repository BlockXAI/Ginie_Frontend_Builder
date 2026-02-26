"""
Game Engine Layer Tool for generating production-quality TypeScript Web3 engine
This is a separate file to keep tools.py manageable
"""

# This will be imported into tools.py
GAME_ENGINE_TOOL_CODE = '''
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
        
        # 1. wallet.ts - Full wallet management
        wallet_ts_content = """/**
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
"""
        
        await create_file("src/engine/wallet.ts", wallet_ts_content)
        files_created.append("src/engine/wallet.ts")
        
        # 2. antiCheat.ts - Cryptographic signing
        anti_cheat_ts_content = """/**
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
"""
        
        await create_file("src/engine/antiCheat.ts", anti_cheat_ts_content)
        files_created.append("src/engine/antiCheat.ts")
        
        # 3. submitResult.ts - Contract interaction
        submit_result_ts_content = f"""/**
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
"""
        
        await create_file("src/engine/submitResult.ts", submit_result_ts_content)
        files_created.append("src/engine/submitResult.ts")
        
        # 4. config.ts - Configuration
        config_ts_content = f"""/**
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
"""
        
        await create_file("src/engine/config.ts", config_ts_content)
        files_created.append("src/engine/config.ts")
        
        # 5. index.ts - Exports
        index_ts_content = """export * from './wallet';
export * from './antiCheat';
export * from './submitResult';
export * from './config';
"""
        
        await create_file("src/engine/index.ts", index_ts_content)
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
'''
