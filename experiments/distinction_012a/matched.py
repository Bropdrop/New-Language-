def rotate(proposals, shift):
    def rename(word):
        return "".join(str((int(c)+shift)%4) for c in word)
    return [sorted((rename(a),rename(b)),key=lambda w:(len(w),w),reverse=True) for a,b in proposals]
