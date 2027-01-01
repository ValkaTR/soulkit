// A plain C face for Newton Dynamics 4 (Julio Jerez, zlib licence, https://github.com/JulioJerez/newton-dynamics), which is C++ only. Called from physics.py through ctypes.
// Places are metres, turns are quaternions x y z w, both as Resonite has them: it is left-handed, but a mirrored world obeys the same laws.
#include "ndNewton.h"
#include <cmath>
#include <cstring>
#include <map>
#include <memory>
#include <vector>

namespace {
struct Stuff { int id; float bounce, rub, radius = 0; };        // what a body is made of; radius: of what can roll
struct Hit { int a, b; float speed; float at[3]; };

class Note : public ndBodyNotify {
public:
    Note(const ndVector& g, Stuff s) : ndBodyNotify(g), stuff(s) {}
    Stuff stuff;
};
Stuff of(const ndBodyKinematic* b) {
    auto* n = dynamic_cast<Note*>(*const_cast<ndBodyKinematic*>(b)->GetNotifyCallback());
    return n ? n->stuff : Stuff{0, .2f, .6f};
}

class Touch : public ndContactNotify {
public:
    explicit Touch(ndScene* s) : ndContactNotify(s) {}
    ndMaterial* GetMaterial(const ndContact* const c, const ndShapeInstance&, const ndShapeInstance&) const override {
        const Stuff a = of(c->GetBody0()), b = of(c->GetBody1());
        const std::pair<int, int> key(int(1000 * (a.bounce > b.bounce ? a.bounce : b.bounce)), int(1000 * std::sqrt(a.rub * b.rub)));
        auto& m = kinds[key];
        if (!m) {
            m.reset(new ndMaterial(m_default));
            m->m_restitution = float(key.first) / 1000;
            m->m_staticFriction0 = m->m_staticFriction1 = float(key.second) / 900;
            m->m_kineticFriction0 = m->m_kineticFriction1 = float(key.second) / 1000;
        }
        return m.get();
    }
    void OnContactCallback(const ndContact* const c, ndFloat32) const override {
        const ndBodyKinematic *a = c->GetBody0(), *b = c->GetBody1();
        float most = .35f;  // softer than this nobody hears
        Hit h{of(a).id, of(b).id, 0, {0, 0, 0}};
        for (ndContactPointList::ndNode* n = c->GetContactPoints().GetFirst(); n; n = n->GetNext()) {
            const ndContactPoint& p = n->GetInfo();
            const ndVector v(a->GetVelocityAtPoint(p.m_point) - b->GetVelocityAtPoint(p.m_point));
            const float s = std::fabs(float(v.DotProduct(p.m_normal).GetScalar()));
            if (s > most) { most = h.speed = s; h.at[0] = p.m_point.m_x; h.at[1] = p.m_point.m_y; h.at[2] = p.m_point.m_z; }
        }
        if (h.speed > 0 && hits.size() < 256) hits.push_back(h);
    }
    mutable std::map<std::pair<int, int>, std::unique_ptr<ndMaterial>> kinds;
    mutable std::vector<Hit> hits;
};

const float ROLL = .3f;  // metres a second, each second

struct World {
    ndWorld w;
    Touch* touch;
    ndVector g;
    std::map<int, ndBodyDynamic*> bodies;
    int next = 1, fresh = 0;
    World() : touch(new Touch(w.GetScene())), g(0.f, -9.81f, 0.f, 0.f) {
        w.SetThreadCount(1);
        w.SetSubSteps(2);
        w.SetSolverIterations(8);
        w.SetContactNotify(ndSharedPtr<ndContactNotify>(touch));
    }
};

ndMatrix place(const float* p, const float* q) { return ndCalculateMatrix(ndQuaternion(q[0], q[1], q[2], q[3]), ndVector(p[0], p[1], p[2], 1.f)); }
ndVector vec(const float* v) { return ndVector(v[0], v[1], v[2], 0.f); }

int put(World* W, const ndShapeInstance& shape, float mass, const float* p, const float* q, float bounce, float rub, float radius = 0) {
    auto* b = new ndBodyDynamic();
    const int id = W->next++;
    b->SetNotifyCallback(ndSharedPtr<ndBodyNotify>(new Note(mass > 0 ? W->g : ndVector::m_zero, Stuff{id, bounce, rub, radius})));
    b->SetMatrix(place(p, q));
    b->SetCollisionShape(shape);
    if (mass > 0) b->SetMassMatrix(mass, shape);
    W->w.AddBody(ndSharedPtr<ndBody>(b));
    W->bodies[id] = b;
    W->fresh = 2;
    return id;
}
// Newton knows no rolling resistance: a ball or a tin would creep over the floor for minutes. What can roll and touches something loses speed evenly, as it does in life
void drag(World* W, float dt) {
    for (auto& i : W->bodies) {
        auto* b = i.second;
        const float r = of(b).radius;
        if (r <= 0 || r > .19f || b->GetInvMass() <= 0 || b->GetSleepState()) continue;  // people are no barrels
        bool touches = false;
        ndBodyKinematic::ndContactMap::Iterator c(b->GetContactMap());
        for (c.Begin(); c && !touches; c++) touches = (*c)->IsActive();
        if (!touches) continue;
        const ndVector v(b->GetVelocity()), o(b->GetOmega());
        const float less = ROLL * dt, fast = float(std::sqrt(v.m_x * v.m_x + v.m_z * v.m_z)), spin = float(std::sqrt(o.DotProduct(o & ndVector::m_triplexMask).GetScalar())) * r;
        const float kv = fast > less ? 1 - less / fast : 0, ko = spin > less ? 1 - less / spin : 0;
        b->SetVelocity(ndVector(v.m_x * kv, v.m_y, v.m_z * kv, 0.f));
        b->SetOmega(o.Scale(ko));
    }
}
ndBodyDynamic* find(World* W, int id) { auto i = W->bodies.find(id); return i == W->bodies.end() ? nullptr : i->second; }
}

#define OUT extern "C" __attribute__((visibility("default")))

OUT World* nw_new() { return new World(); }
OUT void nw_free(World* W) { W->w.Sync(); W->w.CleanUp(); delete W; }
OUT void nw_gravity(World* W, float g) {
    W->g = ndVector(0.f, -g, 0.f, 0.f);
    for (auto& b : W->bodies) if (b.second->GetInvMass() > 0) { b.second->GetNotifyCallback()->SetGravity(W->g); b.second->SetSleepState(false); }
}
// kind 0: a box x y z; 1: a cylinder, upright, radius x, height y; 2: a ball, radius x. mass 0: it does not move by itself, and pushes what it is moved into
OUT int nw_put(World* W, int kind, const float* size, float mass, const float* p, const float* q, float bounce, float rub) {
    ndShapeInstance s(ndSharedPtr<ndShape>(kind == 2 ? static_cast<ndShape*>(new ndShapeSphere(size[0])) : kind == 1 ? static_cast<ndShape*>(new ndShapeCylinder(size[0], size[0], size[1])) : new ndShapeBox(size[0], size[1], size[2])));
    if (kind == 1) s.SetLocalMatrix(ndRollMatrix(90.f * ndDegreeToRad));
    return put(W, s, mass, p, q, bounce, rub, kind ? size[0] : 0.f);
}
// the ground as a map of heights, row after row along z; p: its corner
OUT int nw_ground(World* W, int nx, int nz, float cell, const float* heights, const float* p) {
    // a mesh and no ndShapeHeightfield: that one crashes at its outer edges, and a crate that lies over several of its squares gets pushed about
    ndPolygonSoupBuilder soup;
    soup.Begin();
    auto at = [&](int x, int z) { return ndVector(x * cell, heights[z * nx + x], z * cell, 0.f); };
    for (int z = 0; z + 1 < nz; ++z)
        for (int x = 0; x + 1 < nx; ++x) {
            const ndVector one[3] = {at(x, z), at(x, z + 1), at(x + 1, z + 1)}, two[3] = {at(x, z), at(x + 1, z + 1), at(x + 1, z)};
            soup.AddFace(one, 3, 0);
            soup.AddFace(two, 3, 0);
        }
    soup.End(true);  // flat parts become one face each
    const float q[4] = {0, 0, 0, 1};
    return put(W, ndShapeInstance(ndSharedPtr<ndShape>(new ndShapeStatic_bvh(soup))), 0, p, q, .2f, .7f);
}
OUT void nw_take(World* W, int id) {
    if (auto* b = find(W, id)) { W->w.Sync(); W->bodies.erase(id); W->w.RemoveBody(b); }
}
OUT void nw_move(World* W, int id, const float* p, const float* q) { if (auto* b = find(W, id)) { b->SetMatrixUpdateScene(place(p, q)); b->SetSleepState(false); } }
OUT void nw_speed(World* W, int id, const float* v, const float* turn) { if (auto* b = find(W, id)) { b->SetVelocity(vec(v)); b->SetOmega(vec(turn)); b->SetSleepState(false); } }
// push: mass times speed, at a point of the world
OUT void nw_push(World* W, int id, const float* at, const float* push) {
    auto* b = find(W, id);
    if (!b || b->GetInvMass() <= 0) return;
    const ndVector j(vec(push)), arm(ndVector(at[0], at[1], at[2], 1.f) - b->GetGlobalGetCentreOfMass());
    b->SetVelocity(b->GetVelocity() + j.Scale(b->GetInvMass()));
    b->SetOmega(b->GetOmega() + b->CalculateInvInertiaMatrix().RotateVector((arm & ndVector::m_triplexMask).CrossProduct(j)));
    b->SetSleepState(false);
}
OUT void nw_wake(World* W) { for (auto& b : W->bodies) if (b.second->GetInvMass() > 0) b.second->SetSleepState(false); }
// Newton does not pair a body that moves with one that is as new as itself: things would fall through ground that has only just been measured. So, when something is new, all are announced once more
OUT void nw_step(World* W, float dt) {
    W->w.Update(dt);
    W->w.Sync();
    drag(W, dt);
    if (W->fresh > 0 && --W->fresh >= 0)
        for (auto& b : W->bodies) if (b.second->GetInvMass() > 0) { b.second->SetMatrix(b.second->GetMatrix()); b.second->SetSleepState(false); }
}
// ten numbers for each body that can move: id, place, turn, speed, asleep. Returns how many bodies
OUT int nw_read(World* W, float* out, int most) {
    int n = 0;
    for (auto& i : W->bodies) {
        auto* b = i.second;
        if (b->GetInvMass() <= 0 || n >= most) continue;
        const ndVector p(b->GetPosition()), v(b->GetVelocity());
        const ndQuaternion q(b->GetRotation());
        const float row[10] = {float(i.first), float(p.m_x), float(p.m_y), float(p.m_z), float(q.m_x), float(q.m_y), float(q.m_z), float(q.m_w), float(std::sqrt(v.DotProduct(v & ndVector::m_triplexMask).GetScalar())), float(b->GetSleepState())};
        std::memcpy(out + 10 * n++, row, sizeof row);
    }
    return n;
}
// six numbers for each knock since the last call: both ids, how fast, where
OUT int nw_hits(World* W, float* out, int most) {
    auto& h = W->touch->hits;
    const int n = int(h.size()) < most ? int(h.size()) : most;
    for (int i = 0; i < n; ++i) { const float row[6] = {float(h[i].a), float(h[i].b), h[i].speed, h[i].at[0], h[i].at[1], h[i].at[2]}; std::memcpy(out + 6 * i, row, sizeof row); }
    h.clear();
    return n;
}
OUT int nw_version() { return 400 * 100 + 2; }  // of this file: one more when a function changes
