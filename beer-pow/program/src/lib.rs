use borsh::{BorshDeserialize, BorshSerialize};
use solana_program::{
    account_info::{next_account_info, AccountInfo},
    entrypoint,
    entrypoint::ProgramResult,
    keccak::hashv,
    msg,
    program::invoke_signed,
    program_error::ProgramError,
    program_pack::Pack,
    pubkey::Pubkey,
    sysvar::{clock::Clock, Sysvar},
};
use spl_token::state::Mint;

entrypoint!(process_instruction);

const STATE_SEED: &[u8] = b"beer_state";
const MINT_AUTH_SEED: &[u8] = b"beer_mint_auth";

#[derive(BorshSerialize, BorshDeserialize, Debug, Clone)]
pub struct BeerState {
    pub initialized: bool,
    pub difficulty: u8,
    pub reward_lamports: u64,
    pub mint: Pubkey,
    pub bump_mint_auth: u8,
    pub challenge: [u8; 32],
    pub total_mined: u64,
}

#[derive(BorshSerialize, BorshDeserialize, Debug)]
pub enum BeerInstruction {
    Init {
        difficulty: u8,
        reward_lamports: u64,
        initial_challenge: [u8; 32],
    },
    Mine {
        nonce: u64,
    },
    RotateChallenge {
        new_challenge: [u8; 32],
    },
}

#[derive(thiserror::Error, Debug, Copy, Clone)]
pub enum BeerError {
    #[error("Invalid instruction")]
    InvalidInstruction,
    #[error("Already initialized")]
    AlreadyInitialized,
    #[error("Not initialized")]
    NotInitialized,
    #[error("Invalid proof")]
    InvalidProof,
    #[error("Invalid account")]
    InvalidAccount,
}

impl From<BeerError> for ProgramError {
    fn from(e: BeerError) -> Self {
        ProgramError::Custom(e as u32)
    }
}

pub fn process_instruction(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    instruction_data: &[u8],
) -> ProgramResult {
    let ix = BeerInstruction::try_from_slice(instruction_data)
        .map_err(|_| BeerError::InvalidInstruction)?;

    match ix {
        BeerInstruction::Init {
            difficulty,
            reward_lamports,
            initial_challenge,
        } => init(program_id, accounts, difficulty, reward_lamports, initial_challenge),
        BeerInstruction::Mine { nonce } => mine(program_id, accounts, nonce),
        BeerInstruction::RotateChallenge { new_challenge } => {
            rotate_challenge(program_id, accounts, new_challenge)
        }
    }
}

fn init(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    difficulty: u8,
    reward_lamports: u64,
    initial_challenge: [u8; 32],
) -> ProgramResult {
    let account_info_iter = &mut accounts.iter();
    let initializer = next_account_info(account_info_iter)?;
    let state_ai = next_account_info(account_info_iter)?;
    let mint_ai = next_account_info(account_info_iter)?;

    if !initializer.is_signer {
        return Err(BeerError::InvalidAccount.into());
    }

    let (state_pda, _state_bump) = Pubkey::find_program_address(&[STATE_SEED], program_id);
    if state_pda != *state_ai.key {
        return Err(BeerError::InvalidAccount.into());
    }

    let (mint_auth_pda, bump_mint_auth) =
        Pubkey::find_program_address(&[MINT_AUTH_SEED], program_id);

    let mint = Mint::unpack(&mint_ai.try_borrow_data()?)?;
    if mint.mint_authority != solana_program::program_option::COption::Some(mint_auth_pda) {
        msg!("Mint authority must be mint auth PDA");
        return Err(BeerError::InvalidAccount.into());
    }

    let mut state_data = state_ai.try_borrow_mut_data()?;
    let mut state = if state_data.is_empty() {
        BeerState {
            initialized: false,
            difficulty: 0,
            reward_lamports: 0,
            mint: Pubkey::default(),
            bump_mint_auth,
            challenge: [0; 32],
            total_mined: 0,
        }
    } else {
        BeerState::try_from_slice(&state_data).unwrap_or(BeerState {
            initialized: false,
            difficulty: 0,
            reward_lamports: 0,
            mint: Pubkey::default(),
            bump_mint_auth,
            challenge: [0; 32],
            total_mined: 0,
        })
    };

    if state.initialized {
        return Err(BeerError::AlreadyInitialized.into());
    }

    state.initialized = true;
    state.difficulty = difficulty;
    state.reward_lamports = reward_lamports;
    state.mint = *mint_ai.key;
    state.bump_mint_auth = bump_mint_auth;
    state.challenge = initial_challenge;

    state.serialize(&mut &mut state_data[..])?;
    Ok(())
}

fn mine(program_id: &Pubkey, accounts: &[AccountInfo], nonce: u64) -> ProgramResult {
    let account_info_iter = &mut accounts.iter();
    let miner = next_account_info(account_info_iter)?;
    let state_ai = next_account_info(account_info_iter)?;
    let mint_ai = next_account_info(account_info_iter)?;
    let miner_token_ai = next_account_info(account_info_iter)?;
    let mint_auth_ai = next_account_info(account_info_iter)?;
    let token_program_ai = next_account_info(account_info_iter)?;

    if !miner.is_signer {
        return Err(BeerError::InvalidAccount.into());
    }

    let (state_pda, _) = Pubkey::find_program_address(&[STATE_SEED], program_id);
    if state_pda != *state_ai.key {
        return Err(BeerError::InvalidAccount.into());
    }

    let (mint_auth_pda, bump) = Pubkey::find_program_address(&[MINT_AUTH_SEED], program_id);
    if mint_auth_pda != *mint_auth_ai.key {
        return Err(BeerError::InvalidAccount.into());
    }

    let mut state_data = state_ai.try_borrow_mut_data()?;
    let mut state = BeerState::try_from_slice(&state_data)?;

    if !state.initialized {
        return Err(BeerError::NotInitialized.into());
    }

    if state.mint != *mint_ai.key {
        return Err(BeerError::InvalidAccount.into());
    }

    let clock = Clock::get()?;
    let ts = clock.unix_timestamp.to_le_bytes();

    let digest = hashv(&[
        &state.challenge,
        miner.key.as_ref(),
        &nonce.to_le_bytes(),
        &ts,
    ]);

    if !has_leading_zero_bits(&digest.0, state.difficulty) {
        return Err(BeerError::InvalidProof.into());
    }

    let mint_to_ix = spl_token::instruction::mint_to(
        token_program_ai.key,
        mint_ai.key,
        miner_token_ai.key,
        mint_auth_ai.key,
        &[],
        state.reward_lamports,
    )?;

    invoke_signed(
        &mint_to_ix,
        &[
            mint_ai.clone(),
            miner_token_ai.clone(),
            mint_auth_ai.clone(),
            token_program_ai.clone(),
        ],
        &[&[MINT_AUTH_SEED, &[bump]]],
    )?;

    state.total_mined = state.total_mined.saturating_add(state.reward_lamports);
    state.challenge = digest.0;
    state.serialize(&mut &mut state_data[..])?;

    Ok(())
}

fn rotate_challenge(
    program_id: &Pubkey,
    accounts: &[AccountInfo],
    new_challenge: [u8; 32],
) -> ProgramResult {
    let account_info_iter = &mut accounts.iter();
    let signer = next_account_info(account_info_iter)?;
    let state_ai = next_account_info(account_info_iter)?;

    if !signer.is_signer {
        return Err(BeerError::InvalidAccount.into());
    }

    let (state_pda, _) = Pubkey::find_program_address(&[STATE_SEED], program_id);
    if state_pda != *state_ai.key {
        return Err(BeerError::InvalidAccount.into());
    }

    let mut state_data = state_ai.try_borrow_mut_data()?;
    let mut state = BeerState::try_from_slice(&state_data)?;

    if !state.initialized {
        return Err(BeerError::NotInitialized.into());
    }

    state.challenge = new_challenge;
    state.serialize(&mut &mut state_data[..])?;
    Ok(())
}

fn has_leading_zero_bits(hash: &[u8; 32], difficulty_bits: u8) -> bool {
    let full_bytes = (difficulty_bits / 8) as usize;
    let rem_bits = difficulty_bits % 8;

    for b in hash.iter().take(full_bytes) {
        if *b != 0 {
            return false;
        }
    }

    if rem_bits > 0 {
        let mask: u8 = 0xFF << (8 - rem_bits);
        if (hash[full_bytes] & mask) != 0 {
            return false;
        }
    }

    true
}
