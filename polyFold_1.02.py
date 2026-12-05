##--------------------------------------------------------------------------
##
## ScriptName : polyFoldDoit
## Contents   : fold polygon like paper
## Author     : Joe Wu
## URL        : https://www.youtube.com/@Im3dJoe
## Since      : 2022/03/19
## Version    : 1.01 public release
## Version    : 1.02 fix bug when cluster created rename fail 
## hotKey      :
##               + Ctrl          ----> fast rotate
##               + Shift         ----> step with angle 
##--------------------------------------------------------------------------


import maya.cmds as mc
import math
import re
import maya.mel as mel

def polyFold():
    if mc.window("polyFoldDoitUI", exists = True):
        mc.deleteUI("polyFoldDoitUI")
    polyFoldDoitUI = mc.window("polyFoldDoitUI",title = "polyFold 1.02", w=340)
    mc.frameLayout(labelVisible= False)
    mc.text(l ='')
    mc.rowColumnLayout(nc=15 ,cw=[(1,5),(2,80),(3,40),(4,5),(5,20),(6,5),(7,20),(8,5),(9,20),(10,5),(11,20),(12,5),(13,20),(14,5),(15,50)])
    mc.text(l ='')
    mc.text(l ='Snap Angle:')
    mc.intField('snapAngleV', v = 15 )
    mc.text(l ='')
    mc.button( l= '5',  c= 'updateSNA(5)')
    mc.text(l ='')
    mc.button( l= '10', c= 'updateSNA(10)')
    mc.text(l ='')
    mc.button( l= '15', c= 'updateSNA(15)')
    mc.text(l ='')
    mc.button( l= '30', c= 'updateSNA(30)')
    mc.text(l ='')
    mc.button( l= '45', c= 'updateSNA(45)')
    mc.text(l ='')
    mc.iconTextButton(style='textOnly', l='Fold', rpt=1,bgc = [0.2,0.2,0.2], c='polyFoldDoit()')
    mc.setParent( '..' )
    mc.text(l ='')
    mc.showWindow(polyFoldDoitUI)


def updateSNA(new):
    mc.intField('snapAngleV', e=1, v = new )


def polyFoldDoit():
    global snapStepping
    global pfGeo
    pfGeo = []
    getSV =  mc.intField('snapAngleV', q=1, v =1 )
    snapStepping = getSV
    checCurrentkHUD =  mc.headsUpDisplay(lh=1)
    if checCurrentkHUD is not None:
        for t in checCurrentkHUD:
            mc.headsUpDisplay(t, rem=1)
    global ctx
    ctx = 'plCtx'
    # Delete dragger context if it already exists
    if mc.draggerContext(ctx, exists=True):
        mc.deleteUI(ctx)
    # Create dragger context and set it to the active tool
    mc.draggerContext(ctx, pressCommand = pfPress, rc = pfOff, dragCommand = pfDrag, name=ctx, cursor='crossHair',undoMode='step')
    mc.setToolTo(ctx)

def pfOff():
    global pfGeo
    mc.delete(pfGeo[0], ch=1)
    mc.headsUpDisplay( 'HUDunFoldStep',rem=True)
    cleanList = ('rotOffset','rotBase','rotCC')
    for c in cleanList:
        if mc.objExists(c):
            mc.delete(c)
    mc.setToolTo('selectSuperContext')

def currentStep():
    global viewPortCount
    return viewPortCount

def pfPress():
    global ctx
    global screenX,screenY
    global lockCount
    global storeCount
    global viewPortCount
    global pfGeo
    viewPortCount = 0
    lockCount = 50
    storeCount = 0
    vpX, vpY, _ = mc.draggerContext(ctx, query=True, anchorPoint=True)
    screenX = vpX
    screenY = vpY
    lockX = vpX
    mc.headsUpDisplay( 'HUDunFoldStep', section=1, block=0, blockSize='large', label='Fold Angle', labelFontSize='large', command=currentStep, atr=1)
    selFace = []
    selFace = mc.filterExpand(expand=True ,sm=34)
    if selFace:
        pfGeo = mc.ls(hl=1)
        mc.delete(pfGeo[0], ch=1)
    cleanList = ('rotOffset','rotBase','rotCC')
    for c in cleanList:
        if mc.objExists(c):
            mc.delete(c)
    selGeo = mc.ls(hl=1)
    mc.ConvertSelectionToEdgePerimeter()
    mc.polySelectConstraint(mode =2, type = 0x8000 ,where =2)
    mc.polySelectConstraint(m =0,w=0)
    getEdges = mc.ls(sl=1,fl=1)
    midEdge = getEdges[int((len(getEdges)/2))]
    mc.select(midEdge)
    mc.polySelectConstraint(type=0x8000, propagate=4)
    mc.polySelectConstraint(m =0,w=0,propagate=0)
    contEdges = mc.ls(sl=1,fl=1)
    commonList = list(set(getEdges) - (   set(getEdges) - set(contEdges)  )    )
    mc.select(commonList)
    listVtx = vtxLoopOrder(commonList)
    pA = mc.pointPosition(listVtx[0], w =1)
    pB = mc.pointPosition(listVtx[-1], w =1)
    mc.group( em=True, name='rotBase')
    mc.setAttr('rotBase.translateX',pA[0])
    mc.setAttr('rotBase.translateY',pA[1])
    mc.setAttr('rotBase.translateZ',pA[2])
    mc.group( em=True, name='rotAim')
    mc.setAttr('rotAim.translateX',pB[0])
    mc.setAttr('rotAim.translateY',pB[1])
    mc.setAttr('rotAim.translateZ',pB[2])
    consNode = mc.aimConstraint(('rotAim'),('rotBase'),offset=[0,0,0], weight=1, aimVector=[1,0,0], upVector=[0,1,0], worldUpType='scene')
    mc.select(selFace)
    mc.CreateCluster()
    checkClusterName = mc.ls(sl=1,fl=1,typ='transform')
    mc.rename(checkClusterName, 'rotCC')
    newNode = mc.duplicate('rotBase',rr=1)
    mc.rename(newNode[0],'rotOffset')
    mc.parent('rotOffset', 'rotBase')
    mc.delete('rotBase',constraints=1)
    mc.setAttr('rotOffset.rotateX',0)
    mc.setAttr('rotOffset.rotateY',0)
    mc.setAttr('rotOffset.rotateZ',0)
    mc.parent('rotCC','rotOffset')
    mc.select(selFace)
    cmd = 'doMenuComponentSelection("' + pfGeo[0] +'", "facet");'
    mel.eval(cmd)
    mc.delete('rotAim')
    mc.setAttr('rotBase.visibility',0)




def pfDrag():
    global screenX,screenY
    global viewPortCount
    global lockCount
    global storeCount
    global snapStepping
    modifiers = mc.getModifiers()
    vpX, vpY, _ = mc.draggerContext(ctx, query=True, dragPoint=True)
    stepping = snapStepping
    if(modifiers == 1):
        if screenX > vpX:
            lockCount = lockCount - 1
        else:
            lockCount = lockCount + 1
        screenX = vpX

        if lockCount < -360:
            lockCount = 360
        elif lockCount > 360:
            lockCount = 360
        getX = int(lockCount / stepping)*stepping
        if storeCount != getX:
            storeCount = getX
            mc.setAttr('rotOffset.rotateX',storeCount)
            viewPortCount = storeCount
    elif(modifiers == 4):
        if screenX > vpX:
            lockCount = lockCount - 5
        else:
            lockCount = lockCount + 5
        screenX = vpX

        if lockCount < -360:
            lockCount = 360
        elif lockCount > 360:
            lockCount = 360
        getX = int(lockCount / stepping)*stepping
        if storeCount != getX:
            storeCount = getX
            mc.setAttr('rotOffset.rotateX',storeCount)
            viewPortCount = storeCount
    else:
        if screenX > vpX:
            lockCount = lockCount -1
        else:
            lockCount = lockCount + 1
        screenX = vpX
        if lockCount < -360:
            lockCount = 360
        elif lockCount > 360:
            lockCount = 360
        mc.setAttr('rotOffset.rotateX',lockCount)
        viewPortCount = lockCount

    mc.refresh(f=True)


def vtxLoopOrder(edgelist):
    selEdges = edgelist
    #print(selEdges)
    shapeNode = mc.listRelatives(selEdges[0], fullPath=True , parent=True )
    transformNode = mc.listRelatives(shapeNode[0], fullPath=True , parent=True )
    edgeNumberList = []
    for a in selEdges:
        checkNumber = ((a.split('.')[1]).split('\n')[0]).split(' ')
        for c in checkNumber:
            findNumber = ''.join([n for n in c.split('|')[-1] if n.isdigit()])
            if findNumber:
                edgeNumberList.append(findNumber)
    getNumber = []
    for s in selEdges:
        evlist = mc.polyInfo(s,ev=True)
        checkNumber = ((evlist[0].split(':')[1]).split('\n')[0]).split(' ')
        for c in checkNumber:
            findNumber = ''.join([n for n in c.split('|')[-1] if n.isdigit()])
            if findNumber:
                getNumber.append(findNumber)
    dup = set([x for x in getNumber if getNumber.count(x) > 1])
    getHeadTail = list(set(getNumber) - dup)
    vftOrder = []
    vftOrder.append(getHeadTail[0])
    count = 0
    while len(dup)> 0 and count < 100:
        checkVtx = transformNode[0]+'.vtx['+ vftOrder[-1] + ']'
        velist = mc.polyInfo(checkVtx,ve=True)
        getNumber = []
        checkNumber = ((velist[0].split(':')[1]).split('\n')[0]).split(' ')
        for c in checkNumber:
            findNumber = ''.join([n for n in c.split('|')[-1] if n.isdigit()])
            if findNumber:
                getNumber.append(findNumber)
        findNextEdge = []
        for g in getNumber:
            if g in edgeNumberList:
                findNextEdge = g
        edgeNumberList.remove(findNextEdge)
        checkVtx = transformNode[0]+'.e['+ findNextEdge + ']'
        findVtx = mc.polyInfo(checkVtx,ev=True)
        getNumber = []
        checkNumber = ((findVtx[0].split(':')[1]).split('\n')[0]).split(' ')
        for c in checkNumber:
            findNumber = ''.join([n for n in c.split('|')[-1] if n.isdigit()])
            if findNumber:
                getNumber.append(findNumber)
        gotNextVtx = []
        for g in getNumber:
            if g in dup:
                gotNextVtx = g
        dup.remove(gotNextVtx)
        vftOrder.append(gotNextVtx)
        count +=  1
    vftOrder.append(getHeadTail[1])
    finalList = []
    for v in vftOrder:
        finalList.append(transformNode[0]+'.vtx['+ v + ']' )
    return finalList


polyFold()