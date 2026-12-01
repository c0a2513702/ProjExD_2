import os
import sys
import random
import time
import math
import pygame as pg


WIDTH, HEIGHT = 1100, 650
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 押下キーと移動量の対応を表す辞書
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect
    戻り値：横方向・縦方向の真理値タプル（True：画面内/False：画面外）
    画面内ならTrue、画面外ならFalseを返す関数
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate


def game_over(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を表示する関数
    引数：画面Surface
    返り値：なし
    """
    gameover_img = pg.Surface((WIDTH, HEIGHT))  # ゲームオーバー画面のSurfaceを作成
    gameover_img.fill((0, 0, 0))  # 黒で塗りつぶす
    gameover_img.set_alpha(128)  # 半透明に設定

    font = pg.font.Font(None, 80)  # フォントを設定
    text = font.render("GAME OVER", True, (255, 255, 255))  # テキストを描画
    text_rect = text.get_rect()
    text_rect.center = (WIDTH // 2, HEIGHT // 2)  # テキストの位置を中央に設定
    gameover_img.blit(text, text_rect)  # ゲームオーバー画面にテキストを描画

    kk_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 0.9)  # こうかとんの画像を読み込み

    kk_lrct = kk_img.get_rect()
    kk_lrct.center = text_rect.center
    kk_lrct.right = text_rect.left - 20  # こうかとんの位置をテキストの左側に設定

    kk_rrct = kk_img.get_rect()
    kk_rrct.center = text_rect.center
    kk_rrct.left = text_rect.right + 20  # こうかとんの位置をテキストの右側に設定

    gameover_img.blit(kk_img, kk_lrct)  # ゲームオーバー画面にこうかとんを描画(左)
    gameover_img.blit(kk_img, kk_rrct)  # ゲームオーバー画面にこうかとんを描画(右)

    screen.blit(gameover_img, (0, 0))  # ゲームオーバー画面を画面に描画
    pg.display.update()  # 画面を更新
    time.sleep(5)  # 5秒間表示


def init_bomb() -> tuple[list[pg.Surface],list[int]]:
    """
    10段階の大きさの爆弾Surfaceと,加速度のリストを返す関数
    戻り値：爆弾Surfaceのリスト,加速度のリスト
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20*r, 20*r))  # 爆弾のSurfaceを作成
        pg.draw.circle(bb_img, (255, 0, 0), (10*r, 10*r), 10*r)  # 爆弾の円を描画
        bb_img.set_colorkey((0, 0, 0))  # 黒い部分を透明
        bb_imgs.append(bb_img)  # 爆弾Surfaceをリストに追加
    bb_accs = [a for a in range(1,11)] # 加速度のリストを作成
    return bb_imgs, bb_accs  # 爆弾Surfaceのリストと加速度のリストを返す


def get_kk_img() -> dict[tuple[int, int], pg.Surface]:
    """
    移動方向ごとのこうかとん画像を返す関数
    戻り値：向きと大きさのタプルをキー、Surfaceを値とする辞書
    """
    kk_img = pg.image.load("fig/3.png")  # こうかとんの画像を読み込み\
    kk_img = pg.transform.flip(kk_img, True, False)  # 画像を左右反転
    kk_imgs = {
        (0,0):pg.transform.rotozoom(kk_img, 0, 0.9),  #キー押下がない場合
        (+5,0):pg.transform.rotozoom(kk_img, 0, 0.9),  #右
        (+5,-5):pg.transform.rotozoom(kk_img, 45, 0.9),  #右上
        (0,-5):pg.transform.rotozoom(kk_img, 90, 0.9),  #上
        (-5,-5):pg.transform.rotozoom(kk_img, 135, 0.9),  #左上
        (-5,0):pg.transform.rotozoom(kk_img, 180, 0.9),  #左
        (-5,+5):pg.transform.rotozoom(kk_img, 225, 0.9),  #左下
        (0,+5):pg.transform.rotozoom(kk_img, 270, 0.9),  #下
        (+5,+5):pg.transform.rotozoom(kk_img, 315, 0.9)  #右下
    }  # 辞書に格納
    kk_imgs[(-5,-5)] = pg.transform.flip(kk_imgs[(+5,-5)], True, False)  # 左上の画像を作成
    kk_imgs[(-5,+5)] = pg.transform.flip(kk_imgs[(+5,+5)], True, False)  # 左下の画像を作成
    kk_imgs[(-5,0)] = pg.transform.flip(kk_imgs[(+5,0)], True, False)  # 左の画像を作成
    return kk_imgs  # 辞書を返す


def calc_orientation(org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    追従型爆弾の向きを計算する関数
    引数：
        org: 爆弾のRect
        dst: こうかとんのRect
        current_xy: 現在の移動方向ベクトル
    戻り値：爆弾の向き（x方向の速度, y方向の速度）
    """
    x_diff = dst.centerx - org.centerx  # x方向の距離
    y_diff = dst.centery - org.centery  # y方向の距離

    norm = math.sqrt(x_diff**2 + y_diff**2) # 距離の正規化
    base = math.sqrt(50)  # 速度の基準値（50の平方根)
    if norm < 300 :  #爆弾とこうかとんの距離が300未満の場合
        return current_xy
    return (x_diff / norm * base, y_diff / norm * base)  # 正規化した距離に基づいて速度を計算


def main() -> None:
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")  # 背景画像を読み込み
    kk_dict = get_kk_img()  # こうかとんの画像を辞書に格納
    kk_rct = kk_dict[(0, 0)].get_rect()
    kk_rct.center = 900, 400  # こうかとんの初期位置を設定
    screen.blit(bg_img, [0, 0])  # 背景を描画
    screen.blit(kk_dict[(0, 0)], kk_rct)  # こうかとんを描画

    # 爆弾の画像
    bb_imgs, bb_accs = init_bomb()  # 爆弾の画像と加速度を初期化
    bb_img = bb_imgs[0] # 初期の爆弾画像を設定
    bb_rct = bb_img.get_rect()  # 爆弾のRectを取得
    bb_rct.centerx = random.randint(0, WIDTH) 
    bb_rct.centery = random.randint(0, HEIGHT)  # 爆弾の初期位置をランダムに設定
    vx = random.choice([-1, 1]) * random.randint(1, 5)  # 爆弾の速度をランダムに設定
    vy = random.choice([-1, 1]) * random.randint(1, 5)
    current_xy = (vx, vy)  # 現在の爆弾の速度を保持する変数
    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        screen.blit(bg_img, [0, 0])
        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)

        if check_bound(kk_rct) != (True, True):
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  # 画面外に出ないように元の位置に戻す  
        kk_img = kk_dict[tuple(sum_mv)]  # 移動方向に応じたこうかとんの画像を取得      
        screen.blit(kk_img, kk_rct)  # こうかとんを描画
        current_xy = calc_orientation(bb_rct, kk_rct, current_xy)  # 爆弾の向きを計算
        vx, vy = current_xy  # 計算した向きを速度に反映
        idx = min(tmr // 500,9)
        avx = vx * bb_accs[idx]
        avy = vy * bb_accs[idx]  # 爆弾の加速度を反映した速度を計算
        bb_img = bb_imgs[idx]  # 爆弾の画像を更新
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height  # Rectの大きさも更新
        bb_rct.move_ip(avx, avy)  # 爆弾の位置を更新
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向のはみ出し判定
            vx *= -1
        if not tate:  # 縦方向のはみ出し判定
            vy *= -1
        current_xy = (vx, vy)  # 速度を反映
        screen.blit(bb_img, bb_rct) # 爆弾の描画
        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾の衝突判定
            game_over(screen)  # ゲームオーバー画面を表示
            return
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
