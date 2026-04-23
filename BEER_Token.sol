// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title BEER Token - Fully Decentralized and Transparent ERC-20
 * @notice 
 *   - FIXED SUPPLY: 1,000,000,000 BEER tokens (tổng cung cố định)
 *   - DECENTRALIZED: Không có owner, không thể tạo thêm token
 *   - TRANSPARENT: Tất cả code công khai, audit được trên blockchain
 *   - IMMUTABLE: Một khi deploy, không ai có thể thay đổi quy tắc
 * 
 * @dev
 *   Total Supply: 1,000,000,000 × 10^18
 *   Decimals: 18
 *   Owner: NONE - fully decentralized
 *   Mintable: NO
 *   Pausable: NO
 *   Upgradeable: NO
 */
contract BEER {
    // ====== TOKEN METADATA ======
    string public constant name = "BEER";
    string public constant symbol = "BEER";
    uint8 public constant decimals = 18;
    
    // ====== FIXED TOTAL SUPPLY ======
    // Once deployed, this supply is PERMANENT and CANNOT be increased
    uint256 public constant totalSupply = 1_000_000_000 * 10 ** 18; // 1 billion tokens
    
    // ====== BALANCES & ALLOWANCES ======
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    
    // ====== EVENTS ======
    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    
    /**
     * @dev Constructor - Mint tất cả 1 tỷ token cho person deploy
     * 
     * IMPORTANT: 
     * - Chỉ có thể gọi 1 lần khi deploy
     * - Token được phân phối cho deployer
     * - Không ai có thể tạo token mới sau này
     * - Không thể thay đổi hoặc nâng cấp contract
     */
    constructor() {
        // Phân phối tất cả token cho người deploy
        balanceOf[msg.sender] = totalSupply;
        
        // Emit event để ghi lại việc phân phối
        emit Transfer(address(0), msg.sender, totalSupply);
    }
    
    /**
     * @dev Chuyển token từ người gửi tới địa chỉ nhận
     * @param to Địa chỉ nhận token
     * @param value Số lượng token muốn chuyển
     * @return success Trả về true nếu thành công
     * 
     * TRANSPARENT: Tất cả transfer được ghi trên blockchain
     */
    function transfer(address to, uint256 value) public returns (bool) {
        require(to != address(0), "BEER: cannot transfer to zero address");
        require(balanceOf[msg.sender] >= value, "BEER: insufficient balance");
        
        // Cập nhật balances
        balanceOf[msg.sender] -= value;
        balanceOf[to] += value;
        
        // Emit event để ghi lại transaction
        emit Transfer(msg.sender, to, value);
        return true;
    }
    
    /**
     * @dev Cho phép địa chỉ khác sử dụng token của bạn
     * @param spender Địa chỉ được phép sử dụng
     * @param value Số lượng token được phép sử dụng
     * @return success Trả về true nếu thành công
     * 
     * DECENTRALIZED: Bạn kiểm soát ai có thể dùng token
     */
    function approve(address spender, uint256 value) public returns (bool) {
        allowance[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value);
        return true;
    }
    
    /**
     * @dev Chuyển token từ địa chỉ khác (nếu được cho phép)
     * @param from Địa chỉ gửi token
     * @param to Địa chỉ nhận token
     * @param value Số lượng token
     * @return success Trả về true nếu thành công
     * 
     * TRANSPARENT: Chỉ có thể chuyển nếu được approve trước
     */
    function transferFrom(address from, address to, uint256 value) public returns (bool) {
        require(from != address(0), "BEER: cannot transfer from zero address");
        require(to != address(0), "BEER: cannot transfer to zero address");
        require(balanceOf[from] >= value, "BEER: insufficient balance");
        require(allowance[from][msg.sender] >= value, "BEER: allowance exceeded");
        
        // Cập nhật balances
        balanceOf[from] -= value;
        balanceOf[to] += value;
        allowance[from][msg.sender] -= value;
        
        // Emit event
        emit Transfer(from, to, value);
        return true;
    }
    
    /**
     * @dev Burn (xóa) token của bạn khỏi circulation
     * @param value Số lượng token muốn burn
     * @return success Trả về true nếu thành công
     * 
     * VOLUNTARY: Chỉ bạn mới có thể burn token của mình
     * TRANSPARENT: Tất cả burn được ghi lại trên blockchain
     * 
     * Lưu ý: Không thể burn token của người khác
     * Lưu ý: Token burn là PERMANENT, không thể khôi phục
     */
    function burn(uint256 value) public returns (bool) {
        require(balanceOf[msg.sender] >= value, "BEER: insufficient balance to burn");
        
        // Xóa token khỏi balance
        balanceOf[msg.sender] -= value;
        // Lưu ý: totalSupply KHÔNG THAY ĐỔI (tránh lộn xộn)
        // totalSupply vẫn là 1 tỷ token (những token burn vẫn được tính trong supply)
        
        // Emit event để ghi lại burn
        emit Transfer(msg.sender, address(0), value);
        return true;
    }
    
    /**
     * @dev Kiểm tra allowance của người khác
     * @param owner Chủ token
     * @param spender Người được phép sử dụng
     * @return Số lượng token được phép
     */
    function getAllowance(address owner, address spender) public view returns (uint256) {
        return allowance[owner][spender];
    }
    
    // ====== TRANSPARENCY GUARANTEES ======
    // Các đảm bảo này được ghi vào blockchain mãi mãi:
    // ✅ Không có owner variable - DECENTRALIZED
    // ✅ Không có mint function - SUPPLY IS FIXED
    // ✅ Không có pause/freeze - ALWAYS TRADEABLE
    // ✅ Không có upgrade - IMMUTABLE
    // ✅ Không có whitelist - PERMISSION-LESS
    // ✅ Không có fee mechanism - TRANSPARENT
    
    /**
     * FULL TRANSPARENCY NOTICE:
     * 
     * Source code và ABI công khai trên PolygonScan.
     * Bất kỳ ai cũng có thể:
     *  - Xem toàn bộ source code
     *  - Verify contract trên blockchain
     *  - Kiểm tra tất cả transactions
     *  - Audit smart contract
     * 
     * TOKEN WILL NEVER:
     *  - Tạo token mới (NO MINT)
     *  - Bị freeze (NO PAUSE)
     *  - Thay đổi quy tắc (IMMUTABLE)
     *  - Thu fee (NO TRANSFER TAX)
     *  - Giới hạn trading (NO LIMITS)
     */
}
