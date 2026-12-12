module tb_unpack;
    reg clk=0, reset_n=0;
    reg in_valid=0, in_last=0, out_ready=0;
    reg [63:0] in_data;
    wire in_ready, out_last, out_valid;
    wire [63:0] out_data;
    unpack32 dut(.*);
    integer src, ref_file, i, nwords, ntiles, nsent=0, checked=0, held=0;
    integer stalled=0, simultaneous=0, masked=0, last_bit;
    reg [63:0] previous, expected;
    reg [31:0] lfsr=32'h1357a49b;
    reg was_last;
    initial begin
        src=$fopen("words.txt","r");
        ref_file=$fopen("gold.txt","r");
        if ($fscanf(src,"%d\n",nwords)!=1 || $fscanf(ref_file,"%d\n",ntiles)!=1)
            $fatal(1,"No stimuli");
        #5 clk=1; #5 clk=0;
        reset_n=1;
        for(i=0;i<ntiles*20;i=i+1) begin
            lfsr = {lfsr[30:0],lfsr[31]^lfsr[21]^lfsr[1]^lfsr[0]};
            out_ready = lfsr[5] | lfsr[7];
            if (!in_valid && nsent<nwords && (lfsr[1] | lfsr[3])) begin
                if ($fscanf(src,"%h %d\n",in_data,last_bit)!=2) $fatal(1,"Short input");
                in_last=last_bit;
                in_valid=1;
            end
            #4;
            if (dut.fill > 16) $fatal(1,"Overflow");
            if (held && (out_valid!==1 || out_data!==previous || out_last!==was_last))
                $fatal(1,"Output changed under backpressure");
            held = out_valid && !out_ready;
            previous = out_data;
            was_last = out_last;
            if (held) stalled=stalled+1;
            if (in_valid && !in_ready) masked=masked+1;
            if (in_valid && in_ready) begin
                nsent=nsent+1;
                if (out_valid && out_ready) simultaneous=simultaneous+1;
            end
            if (out_valid && out_ready) begin
                if ($fscanf(ref_file,"%h\n",expected)!=1) $fatal(1,"Unexpected output");
                if (expected!==out_data || out_last!==(checked%8==7))
                    $fatal(1,"Tile %0d: want %h got %h last %b",checked,expected,out_data,out_last);
                checked=checked+1;
            end
            last_bit = (in_valid && in_ready);
            #1 clk=1; #5 clk=0;
            if (last_bit) in_valid=0;
            if (checked==ntiles) begin
                if (nsent!=nwords || dut.fill!==0 || !stalled || !masked || !simultaneous)
                    $fatal(1,"Missing coverage or last input");
                $display("PASS words=%0d tiles=%0d stalled=%0d push_pop=%0d",nsent,checked,stalled,simultaneous);
                $finish;
            end
        end
        $fatal(1,"Timeout");
    end
endmodule
