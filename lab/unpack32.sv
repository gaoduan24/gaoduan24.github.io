// One 256-weight row = 8 adaptive tiles. Input words start at an aligned
// row address, first byte in bits [7:0]. Padding is discarded at row end.
// Accepts well-formed streams from ternary_sram.encode (32 weights/tile).
module unpack32 (
    input wire clk, reset_n,
    input wire [63:0] in_data,
    input wire in_valid, in_last,
    output wire in_ready,
    output reg [63:0] out_data,
    output wire out_valid,
    input wire out_ready,
    output wire out_last
);
    reg [127:0] buffer_q;
    reg [4:0] fill;
    reg [2:0] tile;
    reg row_closed;
    wire [7:0] header = buffer_q[7:0];
    wire dense = header == 8'hff;
    wire [4:0] bytes_used = dense ? 5'd9 : 5'd1 + {2'b00,header[2:0]};
    assign out_valid = fill >= bytes_used;
    assign out_last = tile == 7;
    wire pop = out_valid && out_ready;
    wire [4:0] keep = pop ? fill - bytes_used : fill;
    // The last word can hold multiple short tiles. Do not prefetch
    // the next row while draining them, even when the buffer has room.
    assign in_ready = keep <= 8 && !row_closed;
    wire push = in_valid && in_ready;
    wire [127:0] remainder = pop ? buffer_q >> (8*bytes_used) : buffer_q;
    wire [127:0] append = push ? {64'b0,in_data} << (8*keep) : 128'b0;

    integer i;
    reg [7:0] item;
    always @* begin
        out_data = dense ? buffer_q[71:8] : 64'b0;
        item = 0;
        for(i=0; i<7; i=i+1) begin
            item = buffer_q[(i+1)*8 +: 8];
            if (!dense && i < header)
                out_data[item[4:0]*2 +: 2] = item[7] ? 2'b10 : 2'b01;
        end
    end

    always @(posedge clk) begin
        if (!reset_n || (pop && out_last)) begin
            buffer_q <= 0;
            fill <= 0;
            tile <= 0;
            row_closed <= 0;
        end else begin
            buffer_q <= remainder | append;
            fill <= keep + (push ? 5'd8 : 5'd0);
            if (pop) tile <= tile + 1'b1;
            if (push && in_last) row_closed <= 1;
        end
    end
endmodule
