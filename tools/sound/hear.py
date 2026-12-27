import sherpa_onnx,json,soundfile as sf,re,difflib
d='sherpa-onnx-whisper-base.en/'; r=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=d+'base.en-encoder.int8.onnx',decoder=d+'base.en-decoder.int8.onnx',tokens=d+'base.en-tokens.txt',num_threads=2)
n=lambda s: re.sub('[^a-z ]','',s.lower().replace('centre','center')).split(); tot={'woman':0,'man':0}
for s,t in json.load(open('lines.json')):
    for w in tot:
        a,sr=sf.read(f'wav/{w}/{s}.wav',dtype='float32'); x=r.create_stream(); x.accept_waveform(sr,a); r.decode_stream(x); h=x.result.text; tot[w]+=len(a)/sr
        if n(h)!=n(t): print(w,'|',t,'|',h.strip())
print({k:round(v) for k,v in tot.items()},'seconds')
