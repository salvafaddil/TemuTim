from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models import TeamPost, JoinRequest

bp = Blueprint("requests", __name__)
@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("requests.dashboard"))
    return render_template("requests/landing.html")


@bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    """
    Halaman 'My Team':
    1. Postingan yang dibuat oleh user (created_posts) beserta daftar pelamarnya.
    2. Permintaan bergabung yang dikirim oleh user (my_requests) beserta statusnya.
    3. Kontak anggota tim hanya ditampilkan jika status request == 'accepted'.
    """
    created_posts = (
        TeamPost.query.filter_by(owner_id=current_user.id)
        .order_by(TeamPost.created_at.desc())
        .all()
    )

    my_requests = (
        JoinRequest.query.filter_by(user_id=current_user.id)
        .order_by(JoinRequest.created_at.desc())
        .all()
    )

    return render_template(
        "requests/dashboard.html",
        created_posts=created_posts,
        my_requests=my_requests,
    )


@bp.route("/posts/<int:post_id>/join", methods=["POST"])
@login_required
def send_join_request(post_id):
    """Mengirim join request beserta pesan singkat ke sebuah TeamPost."""
    post = TeamPost.query.get_or_404(post_id)

    # Validasi: Pemilik post tidak bisa melamar ke tim sendiri
    if post.owner_id == current_user.id:
        flash("Kamu tidak bisa mengirim permintaan bergabung ke tim buatanmu sendiri.", "warning")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    # Validasi: Post harus berstatus 'open' dan masih punya sisa slot
    if post.status != "open" or post.slots_remaining <= 0:
        flash("Lowongan tim ini sudah ditutup atau kuota sudah penuh.", "danger")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    # Validasi: Mencegah user melamar dua kali ke post yang sama
    existing_request = JoinRequest.query.filter_by(
        post_id=post.id, user_id=current_user.id
    ).first()
    if existing_request:
        flash("Kamu sudah pernah mengirim permintaan bergabung ke tim ini.", "info")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    message = request.form.get("message", "").strip()
    if not message:
        flash("Silakan tuliskan pesan singkat perkenalan atau alasan bergabung.", "warning")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    new_request = JoinRequest(
        post_id=post.id,
        user_id=current_user.id,
        message=message,
        status="pending",
    )
    db.session.add(new_request)
    db.session.commit()

    flash("Permintaan bergabung berhasil dikirim! Pantau statusnya di halaman My Team.", "success")
    return redirect(url_for("requests.dashboard"))


@bp.route("/requests/<int:request_id>/respond", methods=["POST"])
@login_required
def respond_join_request(request_id):
    """Pemilik post menerima (accept) atau menolak (reject) join request."""
    join_req = JoinRequest.query.get_or_404(request_id)
    post = join_req.post

    # Validasi: Hanya pemilik post yang boleh merespons
    if post.owner_id != current_user.id:
        flash("Kamu tidak memiliki akses untuk memproses permintaan ini.", "danger")
        return redirect(url_for("requests.dashboard"))

    # Validasi: Hanya request berstatus 'pending' yang bisa diproses
    if join_req.status != "pending":
        flash("Permintaan ini sudah diproses sebelumnya.", "info")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    action = request.form.get("action")  # Berisi 'accept' atau 'reject'

    if action == "accept":
        if post.slots_remaining <= 0:
            flash("Gagal menerima: sisa slot tim sudah habis.", "danger")
            return redirect(url_for("posts.post_detail", post_id=post.id))

        join_req.status = "accepted"
        post.slots_remaining -= 1

        # Otomatis tutup post jika seluruh slot sudah terisi
        if post.slots_remaining == 0:
            post.status = "closed"

        db.session.commit()
        flash(f"{join_req.applicant.name} berhasil diterima ke dalam tim!", "success")

    elif action == "reject":
        join_req.status = "rejected"
        db.session.commit()
        flash(f"Permintaan dari {join_req.applicant.name} telah ditolak.", "info")

    else:
        flash("Aksi tidak valid.", "danger")

    # Kembali ke halaman asal (bisa dari halaman detail post atau dashboard)
    next_page = request.form.get("next") or url_for("posts.post_detail", post_id=post.id)
    return redirect(next_page)
