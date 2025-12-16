import os, pickle, base64, io
from PIL import Image
import numpy as np
import face_recognition

PROCESS_SCALE = 0.5
MATCH_TOLERANCE = 0.45
ENC_PATH = 'models/encodings.pkl'

def _load_enc(path=ENC_PATH):
    try:
        with open(path,'rb') as f:
            d = pickle.load(f)
        return d.get('encodings',[]), d.get('names',[])
    except Exception:
        return [], []

def _save_enc(encs,names,path=ENC_PATH):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path,'wb') as f:
        pickle.dump({'encodings':encs,'names':names}, f)

def load_encodings_if_exists(path=ENC_PATH):
    _load_enc(path)

def register_images_from_folder(name, roll, dataset_root='dataset', enc_path=ENC_PATH):
    out = os.path.join(dataset_root, roll)
    new_encs = []; new_names = []
    if not os.path.exists(out):
        return {'saved':0}
    for fname in sorted(os.listdir(out)):
        p = os.path.join(out, fname)
        try:
            img = face_recognition.load_image_file(p)
            boxes = face_recognition.face_locations(img, model='hog')
            if not boxes: continue
            enc = face_recognition.face_encodings(img, boxes)[0]
            new_encs.append(enc); new_names.append(roll)
        except Exception:
            continue
    encs, names = _load_enc(enc_path)
    encs.extend(new_encs); names.extend(new_names)
    _save_enc(encs, names, enc_path)
    return {'saved': len(new_encs)}

def _b64_to_rgb(dataurl):
    header, data = dataurl.split(',',1) if ',' in dataurl else (None,dataurl)
    b = base64.b64decode(data)
    img = Image.open(io.BytesIO(b)).convert('RGB')
    arr = np.array(img)
    return arr

def recognize_images(images_b64, enc_path=ENC_PATH):
    if len(images_b64) < 2:
        return {'name':None,'live':False}
    img0 = _b64_to_rgb(images_b64[0]); img1 = _b64_to_rgb(images_b64[1])
    h0, w0 = img0.shape[:2]; h1, w1 = img1.shape[:2]
    small0 = np.array(Image.fromarray(img0).resize((int(w0*PROCESS_SCALE), int(h0*PROCESS_SCALE))))
    small1 = np.array(Image.fromarray(img1).resize((int(w1*PROCESS_SCALE), int(h1*PROCESS_SCALE))))
    boxes0 = face_recognition.face_locations(small0, model='hog')
    boxes1 = face_recognition.face_locations(small1, model='hog')
    if not boxes0 or not boxes1:
        return {'name':'Unknown','live':False,'distance':None}
    encs1 = face_recognition.face_encodings(small1, boxes1)
    encs_known, names_known = _load_enc(enc_path)
    if len(encs_known)==0:
        return {'name':'Unknown','live':False,'distance':None}
    enc1 = encs1[0]
    dists = face_recognition.face_distance(encs_known, enc1)
    best = int(np.argmin(dists))
    name = names_known[best] if dists.size>0 and dists[best] < MATCH_TOLERANCE else 'Unknown'
    distance = float(dists[best]) if dists.size>0 else None
    live = False
    try:
        def center(box):
            top,right,bottom,left = box
            return ((left+right)/2.0, (top+bottom)/2.0)
        c0 = center(boxes0[0]); c1 = center(boxes1[0])
        motion = ((c0[0]-c1[0])**2 + (c0[1]-c1[1])**2)**0.5
        if motion > 4: live = True
    except Exception:
        live = False
    if name!='Unknown' and live:
        encs_known, names_known = _load_enc(enc_path)
        inds = [i for i,n in enumerate(names_known) if n==name]
        if len(inds)>0:
            avg = np.mean([encs_known[i] for i in inds] + [enc1], axis=0)
            encs_known[inds[0]] = avg
        else:
            encs_known.append(enc1); names_known.append(name)
        _save_enc(encs_known, names_known, enc_path)
    return {'name':name,'live':live,'distance':distance}
